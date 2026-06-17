#!/usr/bin/env python3
"""
sync_catalog.py - Phase 4 / Pipeline A of the Trustable Venue Ingestion Pipeline.
See docs/venue-ingestion-pipeline-plan.md ("Pipeline A - Catalog Sync").

Refreshes stable catalog metadata for VERIFIED, OpenAlex-anchored venues only.
Unverified venues are never synced here (their anchors aren't trusted yet).

Field-level trust rules (from the plan):
  h_index    auto-update              (externally computed, low risk)
  issn       auto if empty/unchanged; quarantine on conflict
  full_name  diff alert               (apply minor diffs; quarantine renames)
  website    review if changed        (apply if empty; quarantine on change)
  core_rank / ccf_tier / field / domain   NOT synced (Rexive-owned or annual)

Every applied field records venue_field_provenance (event_year NULL = catalog
field). Anything risky goes to venue_data_quarantine. The run is bracketed by a
sync_runs row. Embeddings are NOT recomputed here; flag rename/website approvals
for a later embedding refresh.

Usage:
  python _dev/scripts/sync_catalog.py [--dry-run] [--limit N] [--domain cs]
                                 [--mailto you@example.com] [--sleep 1.0]

Requires: pip install supabase python-dotenv
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Optional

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

SOURCE = "openalex"
SOURCE_CONFIDENCE = 0.90
NAME_RENAME_THRESHOLD = 0.90   # below this, a full_name change is a "rename" -> quarantine
PROVENANCE_STALE_DAYS = 60
USER_AGENT = "rexive-catalog-sync/1.0"
DEFAULT_SLEEP = 1.0

FILLER = {"the", "of", "and", "on", "for", "in", "a", "an", "to", "ieee", "acm", "proceedings"}


def normalize_name(s: str) -> str:
    s = (s or "").lower()
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    return " ".join(t for t in s.split() if t and t not in FILLER)


def name_similarity(a: str, b: str) -> float:
    na, nb = normalize_name(a), normalize_name(b)
    if not na or not nb:
        return 0.0
    seq = SequenceMatcher(None, na, nb).ratio()
    ta, tb = " ".join(sorted(na.split())), " ".join(sorted(nb.split()))
    return max(seq, SequenceMatcher(None, ta, tb).ratio())


def norm_issn(s: str) -> str:
    return re.sub(r"[^0-9xX]", "", (s or "")).upper()


def _to_dt(value: Any) -> Optional[datetime]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def http_get_json(url: str, timeout: int = 30) -> Optional[Any]:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except Exception as exc:
        print(f"    WARN: GET {url} -> {exc}")
        return None


def fetch_openalex_source(openalex_id: str, mailto: str) -> Optional[dict]:
    oid = openalex_id.strip().replace("https://openalex.org/", "")
    params = {"mailto": mailto} if mailto else {}
    url = f"https://api.openalex.org/sources/{urllib.parse.quote(oid)}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    data = http_get_json(url)
    return data if isinstance(data, dict) else None


# -- trust substrate writers ---------------------------------------------------
def get_field_provenance(venue_id: str, field_name: str) -> Optional[dict]:
    res = (
        client.table("venue_field_provenance")
        .select("confidence, applied_at, parsed_value")
        .eq("venue_id", venue_id).is_("event_year", "null").eq("field_name", field_name)
        .execute()
    )
    return res.data[0] if res.data else None


def provenance_blocks(prov: Optional[dict], new_value: str, now: datetime) -> bool:
    if not prov:
        return False
    applied = _to_dt(prov.get("applied_at"))
    if applied is None or applied < now - timedelta(days=PROVENANCE_STALE_DAYS):
        return False
    if prov.get("parsed_value") == new_value:
        return False
    return SOURCE_CONFIDENCE < float(prov.get("confidence") or 0.0)


def write_provenance(venue_id: str, field_name: str, value: str, run_id: Optional[int]) -> None:
    existing = (
        client.table("venue_field_provenance").select("id")
        .eq("venue_id", venue_id).is_("event_year", "null").eq("field_name", field_name)
        .execute()
    )
    now = datetime.now(timezone.utc).isoformat()
    payload = {
        "venue_id": venue_id, "field_name": field_name, "source": SOURCE,
        "confidence": SOURCE_CONFIDENCE, "parsed_value": value,
        "observed_at": now, "applied_at": now,
    }
    if existing.data:
        client.table("venue_field_provenance").update(payload).eq("id", existing.data[0]["id"]).execute()
    else:
        client.table("venue_field_provenance").insert(payload).execute()


def quarantine(venue_id: str, field_name: str, proposed: str, current: Optional[str],
               reason: str, run_id: Optional[int]) -> None:
    existing = (
        client.table("venue_data_quarantine").select("id")
        .eq("venue_id", venue_id).is_("event_year", "null")
        .eq("field_name", field_name).eq("status", "pending").execute()
    )
    payload = {
        "venue_id": venue_id, "field_name": field_name, "proposed_value": str(proposed),
        "current_value": (str(current) if current else None), "source": SOURCE,
        "confidence": SOURCE_CONFIDENCE, "reason": reason, "status": "pending",
        "sync_run_id": run_id,
    }
    if existing.data:
        client.table("venue_data_quarantine").update(payload).eq("id", existing.data[0]["id"]).execute()
    else:
        client.table("venue_data_quarantine").insert(payload).execute()


def start_sync_run(dry_run: bool) -> Optional[int]:
    if dry_run:
        return None
    res = client.table("sync_runs").insert(
        {"pipeline": "catalog", "source": SOURCE, "status": "running"}
    ).execute()
    return res.data[0]["id"] if res.data else None


def finish_sync_run(run_id: Optional[int], status: str, counts: dict, errors: list[str]) -> None:
    if run_id is None:
        return
    client.table("sync_runs").update({
        "status": status,
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "records_scanned": counts.get("scanned", 0),
        "records_applied": counts.get("fields_applied", 0),
        "records_quarantined": counts.get("fields_quarantined", 0),
        "errors": errors[:50],
        "stats": counts,
    }).eq("id", run_id).execute()


# -- per-field decision --------------------------------------------------------
def decide_fields(venue: dict, src: dict) -> tuple[dict, list[tuple[str, str, str]]]:
    """Return (apply: {col: value}, quarantine: [(field, proposed, reason)])."""
    apply: dict[str, Any] = {}
    hold: list[tuple[str, str, str]] = []

    # h_index (auto-update, low risk)
    stats = src.get("summary_stats") or {}
    h = stats.get("h_index")
    if isinstance(h, (int, float)) and int(h) != (venue.get("h_index") or -1):
        apply["h_index"] = int(h)

    # issn (auto if empty/unchanged; quarantine on conflict)
    cand_issns = {norm_issn(src.get("issn_l") or "")} | {norm_issn(x) for x in (src.get("issn") or [])}
    cand_issns = {x for x in cand_issns if x}
    cur_issn = norm_issn(venue.get("issn") or "")
    if cand_issns:
        primary = src.get("issn_l") or (src.get("issn") or [None])[0]
        if not cur_issn:
            if primary:
                apply["issn"] = primary
        elif cur_issn not in cand_issns:
            hold.append(("issn", primary or "", "issn_conflict"))

    # full_name (diff alert: apply minor diffs, quarantine renames)
    new_name = (src.get("display_name") or "").strip()
    cur_name = (venue.get("full_name") or "").strip()
    if new_name and new_name != cur_name:
        if not cur_name or name_similarity(cur_name, new_name) >= NAME_RENAME_THRESHOLD:
            apply["full_name"] = new_name
        else:
            hold.append(("full_name", new_name, "name_rename"))

    # website (review if changed: apply if empty, quarantine on change)
    new_site = (src.get("homepage_url") or "").strip()
    cur_site = (venue.get("website") or "").strip()
    if new_site and new_site != cur_site:
        if not cur_site:
            apply["website"] = new_site
        else:
            hold.append(("website", new_site, "website_changed"))

    return apply, hold


COL_TO_FIELD = {"h_index": "h_index", "issn": "issn", "full_name": "full_name", "website": "website"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--domain", help="Restrict to one domain slug")
    parser.add_argument("--mailto", default=os.environ.get("OPENALEX_MAILTO", ""))
    parser.add_argument("--sleep", type=float, default=DEFAULT_SLEEP)
    args = parser.parse_args()

    if not args.mailto:
        print("NOTE: no --mailto / OPENALEX_MAILTO set; using the slower anonymous pool.")

    q = (
        client.table("venues")
        .select("id, acronym, full_name, h_index, issn, website, openalex_id, domain, identity_status")
        .eq("identity_status", "verified")
        .not_.is_("openalex_id", "null")
    )
    if args.domain:
        q = q.eq("domain", args.domain)
    venues = q.execute().data or []
    if args.limit:
        venues = venues[: args.limit]

    print(f"Loaded {len(venues)} verified, anchored venue(s)"
          + (f" (domain={args.domain})" if args.domain else ""))

    run_id = start_sync_run(args.dry_run)
    counts = {"scanned": 0, "no_source": 0, "fields_applied": 0,
              "fields_quarantined": 0, "fields_blocked": 0, "venues_changed": 0}
    errors: list[str] = []
    now = datetime.now(timezone.utc)

    try:
        for v in venues:
            counts["scanned"] += 1
            time.sleep(args.sleep)

            src = fetch_openalex_source(v["openalex_id"], args.mailto)
            if not src:
                counts["no_source"] += 1
                continue

            apply, hold = decide_fields(v, src)

            # Trust gating: never let this sync clobber a stronger, fresh value.
            gated: dict[str, Any] = {}
            for col, val in apply.items():
                prov = get_field_provenance(v["id"], COL_TO_FIELD[col])
                if provenance_blocks(prov, str(val), now):
                    counts["fields_blocked"] += 1
                    if not args.dry_run:
                        quarantine(v["id"], COL_TO_FIELD[col], str(val),
                                   v.get(col), "lower_confidence_conflict", run_id)
                        counts["fields_quarantined"] += 1
                else:
                    gated[col] = val

            line = f"  {v.get('acronym','?'):>10}  apply={list(gated.keys())}  hold={[h[0] for h in hold]}"
            print(line)

            if not args.dry_run:
                if gated:
                    client.table("venues").update(gated).eq("id", v["id"]).execute()
                    for col, val in gated.items():
                        write_provenance(v["id"], COL_TO_FIELD[col], str(val), run_id)
                        counts["fields_applied"] += 1
                    counts["venues_changed"] += 1
                for field_name, proposed, reason in hold:
                    quarantine(v["id"], field_name, proposed, v.get(field_name), reason, run_id)
                    counts["fields_quarantined"] += 1
            else:
                counts["fields_applied"] += len(gated)
                counts["fields_quarantined"] += len(hold)

        finish_sync_run(run_id, "success", counts, errors)
    except Exception as exc:
        errors.append(str(exc))
        finish_sync_run(run_id, "failed", counts, errors)
        raise

    print("\n-- Summary ------------------------------")
    for k in ("scanned", "no_source", "venues_changed", "fields_applied",
              "fields_quarantined", "fields_blocked"):
        print(f"  {k:18s} {counts[k]}")
    if args.dry_run:
        print("\nDry-run: no writes.")
    else:
        print(f"\nsync_run #{run_id}. Review quarantine before trusting flagged renames/site changes.")


if __name__ == "__main__":
    main()
