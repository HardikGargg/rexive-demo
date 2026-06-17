#!/usr/bin/env python3
"""
review_quarantine.py - Step 6 of the Trustable Venue Ingestion Pipeline.
See docs/venue-ingestion-pipeline-plan.md (Rollout step 6: quarantine review).

Human-in-the-loop review for `venue_data_quarantine`. This is the ONLY tool that
promotes a held field value into production. On approval it:
  * writes the value to the correct row -
      - catalog field  (event_year IS NULL)  -> venues.<field_name>
      - deadline field (event_year set)       -> venue_events.<field_name> for (venue,year)
  * records venue_field_provenance so the value is no longer "held",
  * marks the quarantine row approved (reviewer + timestamp).
On rejection it just marks the row rejected (production is untouched).

Anchor *proposals* are reviewed separately by approve_anchors.py; this tool is
for field-level data quarantine only.

NOTE: approving a full_name or website change can require an embedding refresh;
this tool prints a reminder but does not recompute embeddings.

Workflow:
  python _dev/scripts/review_quarantine.py list                       # pending, newest first
  python _dev/scripts/review_quarantine.py list --reason name_rename  # filter by reason
  python _dev/scripts/review_quarantine.py show 42                     # full detail for one row
  python _dev/scripts/review_quarantine.py approve --ids 42,43
  python _dev/scripts/review_quarantine.py reject  --ids 9 --note "wrong source"

Requires: pip install supabase python-dotenv
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from supabase import create_client

from _paths import REPO_ROOT, DEV_ROOT
ROOT = DEV_ROOT
load_dotenv(REPO_ROOT / "server" / ".env")
load_dotenv(ROOT / ".env", override=False)

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_SERVICE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    print("ERROR: SUPABASE_URL / SUPABASE_SERVICE_KEY missing from server/.env")
    sys.exit(1)

client = create_client(SUPABASE_URL, SUPABASE_KEY)

# Fields that live on venue_events (per-year) vs. venues (catalog).
DEADLINE_FIELDS = {"submission_deadline", "notification_date", "conference_date", "location"}
# Catalog columns that must be cast to int before writing.
CATALOG_INT_FIELDS = {"h_index"}
# Catalog columns that must be unique across venues (clash check before apply).
CATALOG_UNIQUE_FIELDS = {"issn", "openalex_id", "dblp_key"}
# Approving a change to these should trigger a later embedding refresh.
EMBEDDING_SENSITIVE_FIELDS = {"full_name", "website"}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def venue_label(venue_id: Optional[str]) -> str:
    if not venue_id:
        return "(unmatched)"
    res = client.table("venues").select("acronym, full_name").eq("id", venue_id).maybe_single().execute()
    v = res.data if res else None
    if not v:
        return venue_id
    return f"{v.get('acronym', '?')} - {(v.get('full_name') or '')[:40]}"


def fetch(status: str, ids: Optional[list[int]], reason: Optional[str],
          source: Optional[str], field: Optional[str], limit: int) -> list[dict]:
    q = client.table("venue_data_quarantine").select("*")
    if ids:
        q = q.in_("id", ids)
    else:
        q = q.eq("status", status)
        if reason:
            q = q.eq("reason", reason)
        if source:
            q = q.eq("source", source)
        if field:
            q = q.eq("field_name", field)
    rows = q.order("created_at", desc=True).execute().data or []
    return rows[:limit] if limit else rows


def anchor_taken_by_other(column: str, value: str, venue_id: str) -> Optional[str]:
    res = client.table("venues").select("id").eq(column, value).execute()
    for row in (res.data or []):
        if row["id"] != venue_id:
            return row["id"]
    return None


def write_provenance(venue_id: str, event_year: Optional[int], field_name: str,
                     source: str, confidence: float, value: str) -> None:
    """Upsert provenance keyed by (venue, event_year-or-catalog, field).

    The unique index uses COALESCE(event_year,-1), an expression PostgREST can't
    target via upsert, so select-then-insert/update by hand.
    """
    q = (
        client.table("venue_field_provenance").select("id")
        .eq("venue_id", venue_id).eq("field_name", field_name)
    )
    q = q.eq("event_year", event_year) if event_year is not None else q.is_("event_year", "null")
    existing = q.execute()
    payload = {
        "venue_id": venue_id, "event_year": event_year, "field_name": field_name,
        "source": source, "confidence": confidence, "parsed_value": value,
        "observed_at": now_iso(), "applied_at": now_iso(),
    }
    if existing.data:
        client.table("venue_field_provenance").update(payload).eq("id", existing.data[0]["id"]).execute()
    else:
        client.table("venue_field_provenance").insert(payload).execute()


def apply_value(row: dict) -> tuple[bool, str]:
    """Write the proposed value into production. Returns (ok, message)."""
    venue_id = row.get("venue_id")
    field = row["field_name"]
    year = row.get("event_year")
    value = row.get("proposed_value")

    if not venue_id:
        return False, "no venue_id (unmatched row); cannot apply"
    if value is None:
        return False, "proposed_value is NULL; nothing to apply"

    is_deadline = year is not None and field in DEADLINE_FIELDS

    if is_deadline:
        existing = (
            client.table("venue_events").select("id")
            .eq("venue_id", venue_id).eq("year", year).maybe_single().execute()
        )
        if existing and existing.data:
            client.table("venue_events").update({field: value}).eq("id", existing.data[0]["id"]).execute()
        else:
            client.table("venue_events").insert(
                {"venue_id": venue_id, "year": year, field: value}
            ).execute()
        return True, f"venue_events.{field} (year {year})"

    # Catalog field -> venues.<field>
    if field in CATALOG_UNIQUE_FIELDS:
        clash = anchor_taken_by_other(field, value, venue_id)
        if clash:
            return False, f"{field}={value} already held by venue {clash}; resolve conflict first"

    write_value: object = value
    if field in CATALOG_INT_FIELDS:
        try:
            write_value = int(float(value))
        except (TypeError, ValueError):
            return False, f"{field} expects an integer, got {value!r}"

    client.table("venues").update({field: write_value}).eq("id", venue_id).execute()
    return True, f"venues.{field}"


def cmd_list(args) -> None:
    rows = fetch("pending", None, args.reason, args.source, args.field, args.limit)
    if not rows:
        print("No pending quarantine rows match.")
        return
    print(f"{'id':>5}  {'field':18s}  {'yr':>4}  {'conf':>4}  {'source':16s}  {'reason':22s}  venue")
    print("-" * 110)
    for r in rows:
        yr = r.get("event_year")
        print(f"{r['id']:>5}  {r['field_name']:18s}  {(str(yr) if yr else '-'):>4}  "
              f"{float(r['confidence']):>4.2f}  {r['source']:16s}  {r['reason']:22s}  "
              f"{venue_label(r.get('venue_id'))}")
    print(f"\n{len(rows)} pending row(s). Use `show <id>` for full values.")


def cmd_show(args) -> None:
    rows = fetch("pending", [args.id], None, None, None, 0)
    if not rows:
        rows = client.table("venue_data_quarantine").select("*").eq("id", args.id).execute().data or []
    if not rows:
        print(f"No quarantine row #{args.id}.")
        return
    r = rows[0]
    print(f"Quarantine #{r['id']}  [{r['status']}]")
    print(f"  venue        : {venue_label(r.get('venue_id'))}  ({r.get('venue_id')})")
    print(f"  field        : {r['field_name']}" + (f"  (year {r['event_year']})" if r.get('event_year') else ""))
    print(f"  reason       : {r['reason']}")
    print(f"  source       : {r['source']}  (confidence {float(r['confidence']):.2f})")
    print(f"  current value: {r.get('current_value')!r}")
    print(f"  proposed     : {r.get('proposed_value')!r}")
    print(f"  created_at   : {r.get('created_at')}")
    if r.get("reviewed_at"):
        print(f"  reviewed     : {r.get('reviewed_by')} at {r.get('reviewed_at')}")


def cmd_approve(args) -> None:
    if not args.ids:
        print("ERROR: --ids required for approve")
        return
    ids = [int(x) for x in args.ids.split(",")]
    rows = fetch("pending", ids, None, None, None, 0)
    if not rows:
        print("No matching pending rows (already reviewed?).")
        return

    print(f"About to approve {len(rows)} field change(s):")
    for r in rows:
        print(f"  #{r['id']} {r['field_name']}={r.get('proposed_value')!r} "
              f"(was {r.get('current_value')!r}) -> {venue_label(r.get('venue_id'))}")
    if not args.yes:
        reply = input("\nProceed? [y/N] ").strip().lower()
        if reply != "y":
            print("Aborted.")
            return

    applied = skipped = 0
    embed_dirty: set[str] = set()
    for r in rows:
        if args.dry_run:
            print(f"  [dry-run] would apply #{r['id']} {r['field_name']}")
            continue
        ok, msg = apply_value(r)
        if not ok:
            print(f"  SKIP #{r['id']}: {msg}")
            skipped += 1
            continue
        write_provenance(
            r["venue_id"], r.get("event_year"), r["field_name"],
            f"{r['source']}+review", float(r["confidence"]), str(r["proposed_value"]),
        )
        client.table("venue_data_quarantine").update({
            "status": "approved", "reviewed_by": args.reviewer, "reviewed_at": now_iso(),
        }).eq("id", r["id"]).execute()
        if r["field_name"] in EMBEDDING_SENSITIVE_FIELDS and r.get("venue_id"):
            embed_dirty.add(r["venue_id"])
        applied += 1
        print(f"  OK   #{r['id']} -> {msg}")

    print(f"\nApplied {applied}, skipped {skipped}." + (" (dry-run)" if args.dry_run else ""))
    if embed_dirty:
        print(f"REMINDER: {len(embed_dirty)} venue(s) had name/website changes - "
              f"schedule an embedding refresh for: {', '.join(sorted(embed_dirty))}")


def cmd_reject(args) -> None:
    if not args.ids:
        print("ERROR: --ids required for reject")
        return
    ids = [int(x) for x in args.ids.split(",")]
    if args.dry_run:
        print(f"[dry-run] would reject {len(ids)} row(s).")
        return
    client.table("venue_data_quarantine").update({
        "status": "rejected", "reviewed_by": args.reviewer, "reviewed_at": now_iso(),
    }).in_("id", ids).execute()
    print(f"Rejected {len(ids)} row(s)." + (f" Note: {args.note}" if args.note else ""))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--reviewer",
                        default=os.environ.get("USER") or os.environ.get("USERNAME") or "operator")
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list", help="List pending quarantine rows")
    p_list.add_argument("--reason", default=None)
    p_list.add_argument("--source", default=None)
    p_list.add_argument("--field", default=None)
    p_list.add_argument("--limit", type=int, default=100)
    p_list.set_defaults(func=cmd_list)

    p_show = sub.add_parser("show", help="Show full detail for one row")
    p_show.add_argument("id", type=int)
    p_show.set_defaults(func=cmd_show)

    p_app = sub.add_parser("approve", help="Approve rows: apply value + record provenance")
    p_app.add_argument("--ids", required=True, help="Comma-separated quarantine ids")
    p_app.add_argument("--yes", action="store_true", help="Skip confirmation prompt")
    p_app.add_argument("--dry-run", action="store_true")
    p_app.set_defaults(func=cmd_approve)

    p_rej = sub.add_parser("reject", help="Reject rows (production untouched)")
    p_rej.add_argument("--ids", required=True, help="Comma-separated quarantine ids")
    p_rej.add_argument("--note", default=None)
    p_rej.add_argument("--dry-run", action="store_true")
    p_rej.set_defaults(func=cmd_reject)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
