#!/usr/bin/env python3
"""
anchor_venues.py - Phase 2 of the Trustable Venue Ingestion Pipeline.
See docs/venue-ingestion-pipeline-plan.md ("The Anchor Pass").

Resolves a canonical identity for each venue using OpenAlex, running in
PROPOSAL MODE: it writes candidate anchors to `venue_anchor_proposals`, it does
NOT touch `venues`. A human approves proposals with `approve_anchors.py`, which
is the only path that writes anchors and flips `identity_status` to `verified`.

Matching is deliberately strict (ordered token-set similarity + ISSN/acronym
cross-checks) to avoid the fuzzy 50%-overlap collisions that corrupted the
catalog previously.

Classification per venue:
  proposed_verified  high confidence  (ISSN match, or name >= VERIFY_THRESHOLD)
  manual_review      plausible        (name >= REVIEW_THRESHOLD)
  unanchored         no usable match

Usage:
  python _dev/scripts/anchor_venues.py [--dry-run] [--limit N] [--domain cs]
                                  [--type journal|conference] [--force]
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
from datetime import datetime, timezone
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

# -- Tuning --------------------------------------------------------------------
VERIFY_THRESHOLD = 0.88   # name score at/above this -> proposed_verified
REVIEW_THRESHOLD = 0.68   # name score at/above this -> manual_review
ISSN_CONFIDENCE = 0.98    # confidence when ISSN matches exactly
DEFAULT_SLEEP = 1.0       # seconds between OpenAlex requests (polite pool)
USER_AGENT = "rexive-anchor-pass/1.0"

# Filler tokens removed before comparison. NOTE: we deliberately KEEP
# distinguishing words like "workshop"/"symposium"/"international" so that
# "AAAI Workshop on X" does NOT collapse into "AAAI".
FILLER = {
    "the", "of", "and", "on", "for", "in", "a", "an", "to", "ieee", "acm",
    "proceedings", "proc", "the", "&",
}


def normalize_name(s: str) -> str:
    s = (s or "").lower()
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    tokens = [t for t in s.split() if t and t not in FILLER]
    return " ".join(tokens)


def norm_acronym(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (s or "").strip().lower())


def norm_issn(s: str) -> str:
    return re.sub(r"[^0-9xX]", "", (s or "")).upper()


def name_similarity(a: str, b: str) -> float:
    """Order-sensitive similarity that penalizes extra distinguishing tokens.

    Combines a raw sequence ratio with a token-sorted ratio. Unlike a plain
    set-overlap, adding tokens ("workshop", "letters") lowers the score, which
    is exactly what we want to avoid sibling-venue collisions.
    """
    na, nb = normalize_name(a), normalize_name(b)
    if not na or not nb:
        return 0.0
    seq = SequenceMatcher(None, na, nb).ratio()
    ta = " ".join(sorted(na.split()))
    tb = " ".join(sorted(nb.split()))
    tsort = SequenceMatcher(None, ta, tb).ratio()
    return max(seq, tsort)


def http_get_json(url: str, timeout: int = 30) -> Optional[Any]:
    try:
        req = urllib.request.Request(
            url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except Exception as exc:
        print(f"    WARN: GET {url} -> {exc}")
        return None


def openalex_search(name: str, mailto: str, want_type: Optional[str]) -> list[dict]:
    """Search OpenAlex /sources for a venue by name. Returns raw result dicts."""
    params = {"search": name[:200], "per-page": "10"}
    if mailto:
        params["mailto"] = mailto
    # OpenAlex source.type uses 'journal' and 'conference' among others.
    if want_type in ("journal", "conference"):
        params["filter"] = f"type:{want_type}"
    url = "https://api.openalex.org/sources?" + urllib.parse.urlencode(params)
    data = http_get_json(url)
    if not data or not isinstance(data, dict):
        return []
    return data.get("results", []) or []


def candidate_issns(res: dict) -> set[str]:
    out: set[str] = set()
    for key in ("issn_l",):
        v = res.get(key)
        if v:
            out.add(norm_issn(v))
    for v in (res.get("issn") or []):
        if v:
            out.add(norm_issn(v))
    return {x for x in out if x}


def score_candidate(venue: dict, res: dict) -> dict:
    """Return {name_score, issn_match, acronym_match, confidence} for one result."""
    display = res.get("display_name") or ""
    abbrev = res.get("abbreviated_title") or ""
    name_score = max(
        name_similarity(venue.get("full_name", ""), display),
        name_similarity(venue.get("full_name", ""), abbrev) if abbrev else 0.0,
    )

    venue_issn = norm_issn(venue.get("issn") or "")
    issn_match = bool(venue_issn) and venue_issn in candidate_issns(res)

    acr = norm_acronym(venue.get("acronym", ""))
    acronym_match = bool(acr) and (
        acr == norm_acronym(abbrev)
        or acr in {norm_acronym(t) for t in display.split()}
    )

    if issn_match:
        confidence = ISSN_CONFIDENCE
    else:
        confidence = name_score
        if acronym_match and confidence < 0.95:
            confidence = min(0.95, confidence + 0.05)

    return {
        "name_score": round(name_score, 4),
        "issn_match": issn_match,
        "acronym_match": acronym_match,
        "confidence": round(confidence, 4),
    }


def classify(confidence: float) -> str:
    if confidence >= VERIFY_THRESHOLD:
        return "proposed_verified"
    if confidence >= REVIEW_THRESHOLD:
        return "manual_review"
    return "unanchored"


def best_match(venue: dict, results: list[dict]) -> Optional[tuple[dict, dict]]:
    best: Optional[tuple[dict, dict]] = None
    for res in results:
        sc = score_candidate(venue, res)
        if best is None or sc["confidence"] > best[1]["confidence"]:
            best = (res, sc)
    return best


def load_venues(args) -> list[dict]:
    q = (
        client.table("venues")
        .select("id, acronym, full_name, type, domain, issn, openalex_id, identity_status")
        .eq("identity_status", "unverified")
    )
    if args.type:
        q = q.eq("type", args.type)
    if args.domain:
        q = q.eq("domain", args.domain)
    res = q.execute()
    venues = res.data or []
    if args.limit:
        venues = venues[: args.limit]
    return venues


def existing_proposal_venue_ids() -> set[str]:
    """Venue ids that already have an OpenAlex proposal (any status)."""
    res = (
        client.table("venue_anchor_proposals")
        .select("venue_id")
        .eq("external_id_type", "openalex")
        .execute()
    )
    return {r["venue_id"] for r in (res.data or [])}


def start_sync_run(dry_run: bool) -> Optional[int]:
    if dry_run:
        return None
    res = (
        client.table("sync_runs")
        .insert({"pipeline": "anchor", "source": "openalex", "status": "running"})
        .execute()
    )
    return res.data[0]["id"] if res.data else None


def finish_sync_run(run_id: Optional[int], status: str, counts: dict, errors: list[str]) -> None:
    if run_id is None:
        return
    client.table("sync_runs").update({
        "status": status,
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "records_scanned": counts.get("scanned", 0),
        "records_applied": counts.get("proposed_verified", 0),
        "records_quarantined": counts.get("manual_review", 0),
        "records_rejected": counts.get("unanchored", 0),
        "errors": errors[:50],
        "stats": counts,
    }).eq("id", run_id).execute()


def store_snapshot(run_id: Optional[int], venue_id: str, url: str, raw: Any) -> Optional[int]:
    if run_id is None:
        return None
    try:
        res = client.table("venue_raw_snapshots").insert({
            "venue_id": venue_id,
            "sync_run_id": run_id,
            "source": "openalex",
            "url": url,
            "raw_data": raw,
        }).execute()
        return res.data[0]["id"] if res.data else None
    except Exception as exc:
        print(f"    WARN: snapshot insert failed: {exc}")
        return None


def upsert_proposal(venue_id: str, ext_id: str, confidence: float,
                    status: str, evidence: dict, run_id: Optional[int],
                    snapshot_id: Optional[int]) -> None:
    client.table("venue_anchor_proposals").upsert({
        "venue_id": venue_id,
        "external_id_type": "openalex",
        "external_id": ext_id,
        "match_confidence": confidence,
        "proposal_status": status,
        "evidence": evidence,
        "sync_run_id": run_id,
        "raw_snapshot_id": snapshot_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }, on_conflict="venue_id,external_id_type").execute()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="No DB writes; print decisions")
    parser.add_argument("--limit", type=int, default=0, help="Max venues to process")
    parser.add_argument("--domain", help="Restrict to one domain slug (e.g. computer_science)")
    parser.add_argument("--type", choices=["journal", "conference"], help="Restrict to one venue type")
    parser.add_argument("--force", action="store_true", help="Re-process venues that already have a proposal")
    parser.add_argument("--mailto", default=os.environ.get("OPENALEX_MAILTO", ""),
                        help="Contact email for the OpenAlex polite pool")
    parser.add_argument("--sleep", type=float, default=DEFAULT_SLEEP, help="Seconds between API calls")
    args = parser.parse_args()

    if not args.mailto:
        print("NOTE: no --mailto / OPENALEX_MAILTO set; using the slower anonymous pool.")

    venues = load_venues(args)
    print(f"Loaded {len(venues)} unverified venue(s)"
          + (f" (domain={args.domain})" if args.domain else "")
          + (f" (type={args.type})" if args.type else ""))

    skip_ids: set[str] = set()
    if not args.force:
        skip_ids = existing_proposal_venue_ids()

    run_id = start_sync_run(args.dry_run)
    counts = {"scanned": 0, "skipped": 0, "proposed_verified": 0,
              "manual_review": 0, "unanchored": 0, "no_results": 0}
    errors: list[str] = []

    try:
        for v in venues:
            if v["id"] in skip_ids:
                counts["skipped"] += 1
                continue

            counts["scanned"] += 1
            time.sleep(args.sleep)

            query = v.get("full_name") or v.get("acronym") or ""
            url = "https://api.openalex.org/sources?search=" + urllib.parse.quote(query[:200])
            results = openalex_search(query, args.mailto, v.get("type"))

            if not results:
                counts["no_results"] += 1
                counts["unanchored"] += 1
                status, conf, ext_id, evidence = "unanchored", 0.0, "", {"reason": "no_openalex_results"}
            else:
                match = best_match(v, results)
                res, sc = match
                conf = sc["confidence"]
                status = classify(conf)
                ext_id = (res.get("id") or "").replace("https://openalex.org/", "")
                evidence = {
                    "matched_display_name": res.get("display_name"),
                    "matched_type": res.get("type"),
                    "name_score": sc["name_score"],
                    "issn_match": sc["issn_match"],
                    "acronym_match": sc["acronym_match"],
                    "candidate_issn_l": res.get("issn_l"),
                    "works_count": res.get("works_count"),
                    "n_results": len(results),
                }
                if status == "unanchored":
                    ext_id = ""  # too weak to anchor; keep for context only
                counts[status] += 1

            decision = f"[{status:17s}] conf={conf:.2f}  {v.get('acronym','?')} - {v.get('full_name','')[:48]}"
            if status != "unanchored":
                decision += f"  => {evidence.get('matched_display_name', '')[:48]}"
            print(decision)

            if not args.dry_run:
                snapshot_id = store_snapshot(run_id, v["id"], url, {"results": results[:5]})
                # Always record a proposal row (even unanchored) so the venue is
                # marked as processed and reviewers can see why it failed.
                upsert_proposal(
                    v["id"], ext_id or "(none)", conf, status,
                    evidence, run_id, snapshot_id,
                )

        finish_sync_run(run_id, "success", counts, errors)
    except Exception as exc:
        errors.append(str(exc))
        finish_sync_run(run_id, "failed", counts, errors)
        raise

    print("\n-- Summary ------------------------------")
    for k in ("scanned", "skipped", "proposed_verified", "manual_review", "unanchored", "no_results"):
        print(f"  {k:18s} {counts[k]}")
    if args.dry_run:
        print("\nDry-run: no proposals written.")
    else:
        print(f"\nWrote proposals (sync_run #{run_id}). Review with approve_anchors.py.")


if __name__ == "__main__":
    main()
