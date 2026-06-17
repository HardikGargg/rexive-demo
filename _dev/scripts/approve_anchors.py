#!/usr/bin/env python3
"""
approve_anchors.py - Phase 2 review/approval path for the Anchor Pass.
See docs/venue-ingestion-pipeline-plan.md ("The Anchor Pass").

This is the ONLY script that writes external-ID anchors onto `venues` and flips
`identity_status` to `verified`. It applies human-approved rows from
`venue_anchor_proposals`, enforcing the anchor-uniqueness rule (one external id
points to at most one venue) and recording field-level provenance.

Workflow:
  1. List proposals:        python _dev/scripts/approve_anchors.py list [--status proposed_verified]
  2. Auto-approve the safe tier (interactive confirm unless --yes):
                            python _dev/scripts/approve_anchors.py approve --status proposed_verified
  3. Approve specific rows: python _dev/scripts/approve_anchors.py approve --ids 12,15,18
  4. Reject rows:           python _dev/scripts/approve_anchors.py reject  --ids 9,10 --note "wrong venue"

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

# external_id_type -> the venues column it anchors
ANCHOR_COLUMN = {"openalex": "openalex_id", "dblp": "dblp_key", "issn": "issn"}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def fetch_proposals(status: Optional[str], ids: Optional[list[int]]) -> list[dict]:
    q = client.table("venue_anchor_proposals").select("*")
    if ids:
        q = q.in_("id", ids)
    elif status:
        q = q.eq("proposal_status", status)
    return q.order("match_confidence", desc=True).execute().data or []


def venue_label(venue_id: str) -> str:
    res = client.table("venues").select("acronym, full_name").eq("id", venue_id).maybe_single().execute()
    v = res.data if res else None
    if not v:
        return venue_id
    return f"{v.get('acronym', '?')} - {(v.get('full_name') or '')[:50]}"


def anchor_taken_by_other(column: str, external_id: str, venue_id: str) -> Optional[str]:
    """Return the id of another venue already holding this external id, if any."""
    res = client.table("venues").select("id").eq(column, external_id).execute()
    for row in (res.data or []):
        if row["id"] != venue_id:
            return row["id"]
    return None


def write_provenance(venue_id: str, field_name: str, source: str,
                     confidence: float, value: str, snapshot_id: Optional[int]) -> None:
    """Upsert a catalog-field (event_year NULL) provenance row by hand.

    The unique index uses COALESCE(event_year,-1), an expression PostgREST can't
    target, so we select-then-insert/update manually.
    """
    existing = (
        client.table("venue_field_provenance")
        .select("id")
        .eq("venue_id", venue_id)
        .is_("event_year", "null")
        .eq("field_name", field_name)
        .execute()
    )
    payload = {
        "venue_id": venue_id,
        "field_name": field_name,
        "source": source,
        "confidence": confidence,
        "parsed_value": value,
        "raw_snapshot_id": snapshot_id,
        "observed_at": now_iso(),
        "applied_at": now_iso(),
    }
    if existing.data:
        client.table("venue_field_provenance").update(payload).eq("id", existing.data[0]["id"]).execute()
    else:
        client.table("venue_field_provenance").insert(payload).execute()


def cmd_list(args) -> None:
    proposals = fetch_proposals(args.status, None)
    if not proposals:
        print("No proposals match.")
        return
    print(f"{'id':>5}  {'status':17s}  {'conf':>5}  {'type':8s}  {'external_id':22s}  venue")
    print("-" * 100)
    for p in proposals:
        print(f"{p['id']:>5}  {p['proposal_status']:17s}  {p['match_confidence']:>5.2f}  "
              f"{p['external_id_type']:8s}  {(p['external_id'] or ''):22s}  {venue_label(p['venue_id'])}")
    print(f"\n{len(proposals)} proposal(s).")


def cmd_approve(args) -> None:
    ids = [int(x) for x in args.ids.split(",")] if args.ids else None
    status = None if ids else (args.status or "proposed_verified")
    proposals = fetch_proposals(status, ids)
    # Only approvable proposals carry a real external id.
    proposals = [p for p in proposals if p["external_id"] and p["external_id"] != "(none)"
                 and p["proposal_status"] != "unanchored"]

    if not proposals:
        print("Nothing to approve.")
        return

    print(f"About to approve {len(proposals)} proposal(s):")
    for p in proposals:
        print(f"  #{p['id']} {p['external_id_type']}={p['external_id']} (conf {p['match_confidence']:.2f}) "
              f"-> {venue_label(p['venue_id'])}")

    if not args.yes:
        reply = input("\nProceed? [y/N] ").strip().lower()
        if reply != "y":
            print("Aborted.")
            return

    applied = skipped = 0
    for p in proposals:
        column = ANCHOR_COLUMN.get(p["external_id_type"])
        if not column:
            print(f"  SKIP #{p['id']}: unknown anchor type {p['external_id_type']}")
            skipped += 1
            continue

        clash = anchor_taken_by_other(column, p["external_id"], p["venue_id"])
        if clash:
            print(f"  SKIP #{p['id']}: {column}={p['external_id']} already held by venue {clash}. "
                  f"Resolve the conflict before approving.")
            skipped += 1
            continue

        if args.dry_run:
            print(f"  [dry-run] would set {column}={p['external_id']} and verify {venue_label(p['venue_id'])}")
            continue

        # Apply the anchor + mark verified.
        client.table("venues").update({
            column: p["external_id"],
            "identity_status": "verified",
        }).eq("id", p["venue_id"]).execute()

        write_provenance(
            p["venue_id"], column, f"anchor_pass:{p['external_id_type']}",
            float(p["match_confidence"]), p["external_id"], p.get("raw_snapshot_id"),
        )

        client.table("venue_anchor_proposals").update({
            "proposal_status": "proposed_verified",
            "reviewed_by": args.reviewer,
            "reviewed_at": now_iso(),
        }).eq("id", p["id"]).execute()

        applied += 1
        print(f"  OK   #{p['id']} verified {venue_label(p['venue_id'])}")

    print(f"\nApplied {applied}, skipped {skipped}."
          + (" (dry-run)" if args.dry_run else ""))


def cmd_reject(args) -> None:
    if not args.ids:
        print("ERROR: --ids required for reject")
        return
    ids = [int(x) for x in args.ids.split(",")]
    if not args.dry_run:
        client.table("venue_anchor_proposals").update({
            "proposal_status": "unanchored",
            "reviewed_by": args.reviewer,
            "reviewed_at": now_iso(),
            "evidence": {"rejected_note": args.note or ""},
        }).in_("id", ids).execute()
    print(f"Rejected {len(ids)} proposal(s)" + (" (dry-run)" if args.dry_run else "") + ".")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reviewer", default=os.environ.get("USER") or os.environ.get("USERNAME") or "operator")
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list", help="List proposals")
    p_list.add_argument("--status", default=None, help="Filter by proposal_status")
    p_list.set_defaults(func=cmd_list)

    p_app = sub.add_parser("approve", help="Approve proposals: write anchor + verify")
    p_app.add_argument("--status", default=None, help="Approve all of this status (default proposed_verified)")
    p_app.add_argument("--ids", default=None, help="Comma-separated proposal ids")
    p_app.add_argument("--yes", action="store_true", help="Skip confirmation prompt")
    p_app.add_argument("--dry-run", action="store_true")
    p_app.set_defaults(func=cmd_approve)

    p_rej = sub.add_parser("reject", help="Reject proposals (mark unanchored)")
    p_rej.add_argument("--ids", required=True, help="Comma-separated proposal ids")
    p_rej.add_argument("--note", default=None, help="Reason for rejection")
    p_rej.add_argument("--dry-run", action="store_true")
    p_rej.set_defaults(func=cmd_reject)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
