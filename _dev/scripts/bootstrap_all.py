#!/usr/bin/env python3
"""
bootstrap_all.py  —  One-shot pipeline bootstrapper for all 353 venues.

Runs every pipeline phase in sequence so the database ends up with:
  • Enriched venue metadata (website, dblp_key, openalex_id, issn)
  • Canonical identity anchors (identity_status = 'verified' where possible)
  • Live deadlines for the current conference cycle
  • deadline_typical_month hint for every conference that has no live deadline

Phases (each independently skippable with --skip-*):
  1  Catalog enrichment  (CCF-Deadlines → DBLP → OpenAlex → Crossref)
  2  Import catalog      (catalog.csv → Supabase venues table)
  3  Anchor pass         (OpenAlex proposal mode → venue_anchor_proposals)
  4  Auto-approve        (proposed_verified proposals → identity_status=verified)
  5  Deadline refresh    (CCF + WikiCFP + direct; bootstrap: unverified allowed)
  6  Typical-month fill  (CCF historical confs[] → venues.deadline_typical_month)
  7  Catalog sync        (OpenAlex live metadata for verified venues)

Usage:
  python _dev/scripts/bootstrap_all.py [--dry-run]
                                  [--skip-enrich] [--skip-import]
                                  [--skip-anchor] [--skip-deadlines]
                                  [--skip-typical-month] [--skip-sync]
                                  [--github-token TOKEN]

Requires: pip install supabase python-dotenv pyyaml httpx
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import zipfile
import io
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from _paths import REPO_ROOT, DEV_ROOT
ROOT = DEV_ROOT

# ── env / Supabase ─────────────────────────────────────────────────────────────
from dotenv import load_dotenv
load_dotenv(REPO_ROOT / "server" / ".env")
load_dotenv(ROOT / ".env", override=False)

import subprocess

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_SERVICE_KEY")

SCRIPTS_DIR = ROOT / "scripts"
SERVER_DIR  = REPO_ROOT / "server"
CLEANUP_DIR = ROOT / "data" / "cleanup"
CCF_CACHE   = CLEANUP_DIR / "ccf_deadlines_index.json"

CCF_SUBS = ["AI", "CG", "CT", "DB", "DS", "HI", "MX", "NW", "SC", "SE"]
RATE     = 1.0  # seconds between external requests


# ─── helpers ──────────────────────────────────────────────────────────────────

def banner(title: str) -> None:
    line = "=" * 70
    print(f"\n{line}\n  {title}\n{line}")


def run_script(name: str, *args: str, check: bool = True) -> int:
    """Run a sibling script as a subprocess, inheriting the current environment."""
    cmd = [sys.executable, str(SCRIPTS_DIR / name)] + list(args)
    print(f"$ {' '.join(str(c) for c in cmd)}")
    result = subprocess.run(cmd, cwd=str(REPO_ROOT), env=os.environ.copy())
    if check and result.returncode != 0:
        print(f"ERROR: {name} exited {result.returncode}")
        sys.exit(result.returncode)
    return result.returncode


def make_client():
    if not SUPABASE_URL or not SUPABASE_KEY:
        print("ERROR: SUPABASE_URL / SUPABASE_SERVICE_KEY missing from server/.env")
        sys.exit(1)
    from supabase import create_client
    return create_client(SUPABASE_URL, SUPABASE_KEY)


def github_headers(token: Optional[str]) -> dict:
    h = {"Accept": "application/vnd.github+json", "User-Agent": "rexive-bootstrap/1.0"}
    t = token or os.getenv("GITHUB_TOKEN") or os.getenv("GH_TOKEN")
    if t:
        h["Authorization"] = f"Bearer {t}"
    return h


# ─── Phase 5: deadline refresh in bootstrap mode ─────────────────────────────

def phase_deadline_refresh(client, dry_run: bool) -> None:
    """Run deadline_refresh.run_all with require_verified=False (bootstrap)."""
    banner("Phase 5 — Deadline Refresh  [bootstrap: all venues, not just verified]")
    if dry_run:
        print("  DRY-RUN: skipping network calls")
        return

    sys.path.insert(0, str(SERVER_DIR))
    try:
        from deadline_refresh import run_all  # type: ignore
    except ImportError as exc:
        print(f"ERROR importing deadline_refresh: {exc}")
        return

    stats = run_all(
        client,
        wikicfp_limit=200,
        direct_limit=30,
        skip_direct=False,
        require_verified=False,   # bootstrap: apply to all venues regardless of identity_status
    )

    print(f"\n  Venues scanned   : {stats.venues_scanned}")
    print(f"  Candidates found : {stats.candidates_found}")
    print(f"  Events upserted  : {stats.events_upserted}")
    print(f"  Events changed   : {stats.events_changed}")
    print(f"  Events quarantined: {stats.events_quarantined}")
    print(f"  Events rejected  : {stats.events_rejected}")
    if stats.errors:
        print(f"  Errors ({len(stats.errors)}): {stats.errors[:5]}")


# ─── Phase 6: typical-month fill ──────────────────────────────────────────────

def _load_ccf_yaml_from_zip(token: Optional[str]) -> list[dict]:
    """
    Download the ccfddl/ccf-deadlines repo as a ZIP and parse all YAML files.
    Returns a flat list of conference item dicts.
    """
    try:
        import httpx
        import yaml as yaml_mod
    except ImportError:
        print("  WARN: httpx or pyyaml not installed; cannot load CCF zip")
        return []

    zip_url = "https://codeload.github.com/ccfddl/ccf-deadlines/zip/refs/heads/main"
    print(f"  Downloading CCF-deadlines repo zip …")
    try:
        r = httpx.get(zip_url, headers={"User-Agent": "rexive-bootstrap/1.0"},
                      timeout=120, follow_redirects=True)
        if r.status_code != 200:
            print(f"  WARN: zip download returned {r.status_code}")
            return []
    except Exception as exc:
        print(f"  WARN: zip download failed: {exc}")
        return []

    items: list[dict] = []
    with zipfile.ZipFile(io.BytesIO(r.content)) as zf:
        for name in zf.namelist():
            if not (name.endswith(".yml") or name.endswith(".yaml")):
                continue
            if "/conference/" not in name:
                continue
            try:
                raw = zf.read(name).decode("utf-8", errors="replace")
                parsed = yaml_mod.safe_load(raw) or []
                if isinstance(parsed, dict):
                    parsed = [parsed]
                items.extend(parsed)
            except Exception:
                continue
    print(f"  Loaded {len(items)} conference entries from zip")
    return items


def _load_ccf_yaml_from_api(token: Optional[str]) -> list[dict]:
    """
    Fetch CCF YAML items from GitHub API (file-by-file).
    Falls back to zip on rate-limit or incomplete result.
    """
    try:
        import httpx
        import yaml as yaml_mod
    except ImportError:
        print("  WARN: httpx or pyyaml not installed")
        return []

    headers = github_headers(token)
    items: list[dict] = []
    MIN_ITEMS = 200

    with httpx.Client(timeout=30, follow_redirects=True) as client:
        for sub in CCF_SUBS:
            api_url = (
                f"https://api.github.com/repos/ccfddl/ccf-deadlines/contents/conference/{sub}"
            )
            time.sleep(RATE)
            try:
                resp = client.get(api_url, headers=headers)
                if resp.status_code == 403:
                    print(f"  Rate-limited on sub={sub}; switching to zip")
                    return _load_ccf_yaml_from_zip(token) if len(items) < MIN_ITEMS else items
                if resp.status_code != 200:
                    continue
                files = resp.json()
            except Exception:
                continue

            if not isinstance(files, list):
                continue

            for fi in files:
                name = fi.get("name", "")
                if not (name.endswith(".yml") or name.endswith(".yaml")):
                    continue
                url = fi.get("download_url")
                if not url:
                    continue
                time.sleep(RATE)
                try:
                    raw = client.get(url, headers={"User-Agent": "rexive-bootstrap/1.0"})
                    if raw.status_code != 200:
                        continue
                    parsed = yaml_mod.safe_load(raw.text) or []
                    if isinstance(parsed, dict):
                        parsed = [parsed]
                    items.extend(parsed)
                except Exception:
                    continue

    if len(items) < MIN_ITEMS:
        print(f"  API returned only {len(items)} items; retrying via zip")
        items = _load_ccf_yaml_from_zip(token)

    return items


def _build_typical_month_map(items: list[dict]) -> dict[str, int]:
    """
    Given a list of CCF YAML items (each with optional `confs` array and `dblp` key),
    return {acronym_upper: typical_month} where typical_month is the mode of past
    submission-deadline months across all recorded editions.
    """
    result: dict[str, int] = {}

    for it in items:
        title = (it.get("title") or "").strip().upper()
        dblp  = (it.get("dblp")  or "").strip().lower()
        confs = it.get("confs")
        if not confs or not isinstance(confs, list):
            continue

        months: list[int] = []
        for c in confs:
            dl = c.get("deadline") or c.get("abstract_deadline")
            if not dl:
                continue
            dl_str = str(dl).strip()
            m = re.match(r"(\d{4})-(\d{2})-(\d{2})", dl_str)
            if m:
                months.append(int(m.group(2)))

        if not months:
            continue

        typical = Counter(months).most_common(1)[0][0]
        if title:
            result[title] = typical
        if dblp:
            result[f"dblp:{dblp}"] = typical

    return result


def phase_typical_month(client, dry_run: bool, token: Optional[str]) -> None:
    """
    Fill venues.deadline_typical_month from CCF historical data.
    Also estimates for non-CCF venues using their existing venue_events history.
    """
    banner("Phase 6 — Deadline Typical Month")

    # ── 6a: load CCF historical data ─────────────────────────────────────────
    print("  Loading CCF historical deadline data …")
    cached_items: list[dict] = []

    # Re-use cached CCF index if present (built by prune_venue_policy.py)
    if CCF_CACHE.exists():
        try:
            cached = json.loads(CCF_CACHE.read_text(encoding="utf-8"))
            # The cache stores titles/dblps sets — not the full items with confs[].
            # So we always need to fetch the full YAML for typical-month extraction.
            print(f"  CCF title cache found but does not contain confs[]; fetching full YAML")
        except Exception:
            pass

    ccf_items = _load_ccf_yaml_from_api(token)
    if not ccf_items:
        print("  WARN: Could not load CCF data; skipping CCF typical-month fill")
    else:
        print(f"  Loaded {len(ccf_items)} CCF conference entries")

    typical_map = _build_typical_month_map(ccf_items)
    print(f"  Built typical-month map for {len(typical_map)} entries")

    # ── 6b: load all conference venues from DB ────────────────────────────────
    # Check if the column exists (migration 015 applied?)
    try:
        test = (
            client.table("venues")
            .select("id, deadline_typical_month")
            .limit(1)
            .execute()
        )
    except Exception as exc:
        if "deadline_typical_month" in str(exc):
            print("  WARN: 'deadline_typical_month' column missing.")
            print("  Apply supabase/migrations/015_venue_bootstrap.sql first:")
            print("    python _dev/scripts/apply_migration.py supabase/migrations/015_venue_bootstrap.sql")
            return
        raise

    venues = (
        client.table("venues")
        .select("id, acronym, dblp_key, deadline_typical_month")
        .eq("type", "conference")
        .execute()
        .data or []
    )
    print(f"  Found {len(venues)} conference venues in DB")

    updated_ccf = 0
    updated_events = 0
    skipped_already = 0

    for v in venues:
        vid     = v["id"]
        acronym = (v.get("acronym") or "").strip().upper()
        dblp    = (v.get("dblp_key") or "").strip().lower()
        current = v.get("deadline_typical_month")

        # Skip if already set
        if current is not None:
            skipped_already += 1
            continue

        typical: Optional[int] = None

        # dblp_key match first (more precise)
        if dblp:
            slug = dblp.split("/")[-1]
            typical = typical_map.get(f"dblp:{slug}")

        # acronym match fallback
        if typical is None and acronym:
            typical = typical_map.get(acronym)

        # ── 6c: fallback — infer from existing venue_events ──────────────────
        if typical is None:
            events = (
                client.table("venue_events")
                .select("submission_deadline")
                .eq("venue_id", vid)
                .not_.is_("submission_deadline", "null")
                .execute()
                .data or []
            )
            months = []
            for e in events:
                dl = e.get("submission_deadline")
                if dl:
                    m = re.match(r"\d{4}-(\d{2})", str(dl))
                    if m:
                        months.append(int(m.group(1)))
            if months:
                typical = Counter(months).most_common(1)[0][0]

        if typical is None:
            continue

        if not dry_run:
            try:
                client.table("venues").update(
                    {"deadline_typical_month": typical}
                ).eq("id", vid).execute()
                if dblp and f"dblp:{dblp.split('/')[-1]}" in typical_map:
                    updated_ccf += 1
                else:
                    updated_events += 1
            except Exception as exc:
                print(f"  WARN {acronym}: {exc}")
        else:
            month_name = datetime(2000, typical, 1).strftime("%B")
            print(f"    DRY: {acronym:15s} → typically due in {month_name}")
            updated_ccf += 1

    print(f"\n  Updated from CCF data     : {updated_ccf}")
    print(f"  Updated from venue_events : {updated_events}")
    print(f"  Already set (skipped)     : {skipped_already}")
    not_set = len(venues) - updated_ccf - updated_events - skipped_already
    print(f"  No data available         : {not_set}")


# ─── main ─────────────────────────────────────────────────────────────────────

def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run",            action="store_true", help="Skip all writes (phases 5-7)")
    ap.add_argument("--skip-enrich",        action="store_true", help="Skip Phase 1 (catalog enrichment)")
    ap.add_argument("--skip-import",        action="store_true", help="Skip Phase 2 (catalog import)")
    ap.add_argument("--skip-anchor",        action="store_true", help="Skip Phase 3+4 (anchor pass + approve)")
    ap.add_argument("--skip-deadlines",     action="store_true", help="Skip Phase 5 (deadline refresh)")
    ap.add_argument("--skip-typical-month", action="store_true", help="Skip Phase 6 (typical month fill)")
    ap.add_argument("--skip-sync",          action="store_true", help="Skip Phase 7 (catalog sync)")
    ap.add_argument("--github-token",       default=None,        help="GitHub token for CCF-Deadlines API")
    return ap.parse_args()


def main() -> None:
    args = parse_args()

    if args.github_token:
        os.environ["GITHUB_TOKEN"] = args.github_token

    print("\n" + "=" * 70)
    print("  Rexive Bootstrap Pipeline")
    print(f"  Started: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")
    print("=" * 70)

    # ── Phase 1: Catalog Enrichment ───────────────────────────────────────────
    if not args.skip_enrich:
        banner("Phase 1 — Catalog Enrichment  (CCF → DBLP → OpenAlex → Crossref)")
        run_script("enrich_venue_catalog.py")
    else:
        print("\n[SKIP] Phase 1 — Catalog Enrichment")

    # ── Phase 2: Import Catalog to Supabase ──────────────────────────────────
    if not args.skip_import:
        banner("Phase 2 — Import Catalog to Supabase")
        # Embeddings are expensive; skip here, run backfill-venue-embeddings separately
        run_script("import_venue_catalog.py", "--no-embeddings")
    else:
        print("\n[SKIP] Phase 2 — Import Catalog")

    # ── Phase 3+4: Anchor Pass + Auto-Approve ────────────────────────────────
    if not args.skip_anchor:
        banner("Phase 3 — Anchor Pass  (OpenAlex proposal mode)")
        run_script("anchor_venues.py")

        banner("Phase 4 — Auto-Approve High-Confidence Anchors")
        run_script("approve_anchors.py", "approve",
                   "--status", "proposed_verified",
                   "--yes")
    else:
        print("\n[SKIP] Phase 3+4 — Anchor Pass + Approve")

    # ── Phases 5-7 need a live Supabase client ────────────────────────────────
    client = make_client()

    # ── Phase 5: Deadline Refresh (bootstrap mode) ────────────────────────────
    if not args.skip_deadlines:
        phase_deadline_refresh(client, args.dry_run)
    else:
        print("\n[SKIP] Phase 5 — Deadline Refresh")

    # ── Phase 6: Typical Month Fill ───────────────────────────────────────────
    if not args.skip_typical_month:
        phase_typical_month(client, args.dry_run, args.github_token)
    else:
        print("\n[SKIP] Phase 6 — Typical Month Fill")

    # ── Phase 7: Catalog Sync for Verified Venues ────────────────────────────
    if not args.skip_sync:
        banner("Phase 7 — Catalog Sync  (OpenAlex live metadata for verified venues)")
        if args.dry_run:
            run_script("sync_catalog.py", "--dry-run")
        else:
            run_script("sync_catalog.py")
    else:
        print("\n[SKIP] Phase 7 — Catalog Sync")

    # ── Summary ───────────────────────────────────────────────────────────────
    banner("Bootstrap Complete")
    try:
        venues = client.table("venues").select("id", count="exact").execute()
        total = venues.count or 0
        verified = (
            client.table("venues")
            .select("id", count="exact")
            .eq("identity_status", "verified")
            .execute()
            .count or 0
        )
        events = (
            client.table("venue_events")
            .select("id", count="exact")
            .gte("submission_deadline", datetime.now(timezone.utc).isoformat())
            .execute()
            .count or 0
        )
        with_month = (
            client.table("venues")
            .select("id", count="exact")
            .not_.is_("deadline_typical_month", "null")
            .execute()
            .count or 0
        )
        print(f"  Total venues in DB        : {total}")
        print(f"  Verified (anchored)       : {verified}")
        print(f"  Future active deadlines   : {events}")
        print(f"  Venues with typical month : {with_month}")
    except Exception as exc:
        print(f"  Summary query failed: {exc}")

    print()


if __name__ == "__main__":
    main()
