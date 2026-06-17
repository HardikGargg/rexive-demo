#!/usr/bin/env python3
"""
prune_non_cs_ece.py
Remove all venues, fellowships, and grants that are NOT related to
Computer Science (CS) or Electrical & Computer Engineering (ECE).

Usage:
  # Phase A – audit only (writes CSVs to data/cleanup/, no DB writes)
  python _dev/scripts/prune_non_cs_ece.py --dry-run

  # Phase B – export backup JSON before any deletes
  python _dev/scripts/prune_non_cs_ece.py --export backups/prune_2026-06-17/

  # Phase C – execute DB + offline file cleanup
  python _dev/scripts/prune_non_cs_ece.py --execute

  # Optional entity filter
  python _dev/scripts/prune_non_cs_ece.py --dry-run --entity venues
  python _dev/scripts/prune_non_cs_ece.py --dry-run --entity fellowships

Requires: pip install supabase python-dotenv
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from supabase import create_client

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
from _paths import REPO_ROOT, DEV_ROOT
ROOT = DEV_ROOT
load_dotenv(REPO_ROOT / "server" / ".env")
load_dotenv(ROOT / ".env", override=False)

CATALOG_PATH = ROOT / "data" / "venues" / "catalog.csv"
ALIASES_PATH = ROOT / "data" / "venues" / "aliases.csv"
QUARANTINE_PATH = ROOT / "data" / "venues" / "quarantine.csv"
CONFERENCES_DB_PATH = ROOT / "conferences_database.csv"
GLOBAL_FIELD_VENUES_PATH = ROOT / "scripts" / "data" / "global_field_venues.csv"
FELLOWSHIPS_CSV_CANDIDATES = [
    ROOT / "fellowships.csv",
    ROOT / "data" / "fellowships.csv",
    Path("H:/RESENT/fellowships.csv"),
]
CLEANUP_DIR = ROOT / "data" / "cleanup"

# ---------------------------------------------------------------------------
# Supabase client
# ---------------------------------------------------------------------------
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_SERVICE_KEY") or os.environ.get("SUPABASE_SERVICE_ROLE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    print("ERROR: SUPABASE_URL / SUPABASE_SERVICE_KEY missing from server/.env")
    sys.exit(1)

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# ---------------------------------------------------------------------------
# Classification constants
# ---------------------------------------------------------------------------

# Domains that are always kept (computer_science already handled by domain check)
KEEP_DOMAINS = {"computer_science"}

# Domains that are always deleted (no ECE gate needed)
DELETE_DOMAINS = {
    "medicine", "life_sciences", "physical_sciences", "business_economics",
    "management_logistics", "social_sciences", "humanities_arts", "law",
    "environmental_earth", "agriculture_food", "education", "multidisciplinary",
}

# Engineering venues pass through ECE keyword gate
ENGINEERING_DOMAIN = "engineering"

# ECE keep keywords (case-insensitive)
ECE_KEEP_KEYWORDS = [
    "electrical", "electronics", "electronic", "communication", "communications",
    "telecom", "signal processing", "vlsi", "circuit", "circuits",
    "microelectronics", "photonics", "optics", "antenna", "microwave",
    "radar", "embedded", "fpga", "asic", "power electronics", "solid-state",
    "semiconductor", "nanoelectronics", "computer engineering", "ece", r"\bee\b",
    "icc", "globecom", "iecon", "ecoc", "iscas", "dac", "isscc", "edoc",
]
_ECE_KEEP_RE = re.compile(
    "|".join(ECE_KEEP_KEYWORDS), re.IGNORECASE
)

# ECE exclude keywords (match without a keep → delete; match with keep → review)
ECE_EXCLUDE_KEYWORDS = [
    "mechanical", "mechatronics", "civil", "structural", "biomedical",
    "medicine", r"\brobotics\b", "aerospace", "materials", "composites",
    "construction", "chemical", r"\benvironmental energy\b", "applied energy",
]
_ECE_EXCLUDE_RE = re.compile(
    "|".join(ECE_EXCLUDE_KEYWORDS), re.IGNORECASE
)

# Fellowship keep patterns
FELLOWSHIP_KEEP_PATTERNS = [
    "computer science", r"\bcs\b", "computing", "software", "artificial intelligence",
    r"\bai\b", "ai/ml", "machine learning", "data science", "cybersecurity",
    "information technology", "electrical engineering", "electronics", r"\bece\b",
    "computer engineering", r"\bieee\b", "nsf cise", "nsf eccs", "vlsi",
    "semiconductor", "embedded", "gpu", "computer vision", "nlp",
]
_FELLOWSHIP_KEEP_RE = re.compile(
    "|".join(FELLOWSHIP_KEEP_PATTERNS), re.IGNORECASE
)

# Fellowship delete patterns (only act when no keep signal)
FELLOWSHIP_DELETE_PATTERNS = [
    "medicine", "clinical", "oncology", "biology", "genomics", "agriculture",
    r"\blaw\b", "humanities", "economics", "finance", "sociology", "psychology",
    r"\beducation\b(?!.*(?:edtech|cs education|computer))",
]
_FELLOWSHIP_DELETE_RE = re.compile(
    "|".join(FELLOWSHIP_DELETE_PATTERNS), re.IGNORECASE
)

BATCH_SIZE = 200


# ---------------------------------------------------------------------------
# Classification helpers
# ---------------------------------------------------------------------------

def classify_venue(row: dict, label_slugs: set[str]) -> tuple[Literal["keep", "delete", "review"], str]:
    """Return (decision, reason) for a single venue row."""
    domain = (row.get("domain") or "").strip().lower()
    ccf = (row.get("ccf_tier") or "").strip().upper()

    # CCF-tier overrides everything — treat as CS keep
    if ccf in ("A", "B", "C"):
        return "keep", f"ccf_tier={ccf}"

    # CS label slug
    cs_label = any(s.startswith("cs.") for s in label_slugs)
    if cs_label:
        return "keep", "cs.* label slug"

    # ECE label slug
    if "eng.electrical" in label_slugs:
        return "keep", "eng.electrical label slug"

    # Domain: computer_science
    if domain == "computer_science":
        return "keep", "domain=computer_science"

    # Domain: explicit delete list
    if domain in DELETE_DOMAINS:
        return "delete", f"domain={domain} in delete list"

    # Domain: engineering → ECE keyword gate
    if domain == ENGINEERING_DOMAIN:
        text = " ".join(filter(None, [
            row.get("acronym", ""),
            row.get("full_name", ""),
            row.get("field", ""),
            row.get("subfield", ""),
            row.get("website", ""),
        ])).lower()
        has_keep = bool(_ECE_KEEP_RE.search(text))
        has_exclude = bool(_ECE_EXCLUDE_RE.search(text))

        if has_keep and has_exclude:
            return "review", "engineering: both keep and exclude keywords matched"
        if has_keep:
            return "keep", "engineering: ECE keep keyword"
        if has_exclude:
            return "delete", "engineering: exclude keyword, no ECE signal"
        # No keyword match at all for engineering
        return "delete", "engineering: no ECE keyword match"

    # Unknown domain — delete by default (conservative)
    if domain:
        return "delete", f"domain={domain} not in keep/engineering set"

    # Null domain with no label signal — delete
    return "delete", "no domain, no CS/ECE label"


def classify_fellowship(row: dict, label_slugs: set[str]) -> tuple[Literal["keep", "delete", "review"], str]:
    """Return (decision, reason) for a single fellowship/grant row."""
    # Label slug check
    if any(s.startswith("cs.") for s in label_slugs) or "eng.electrical" in label_slugs:
        return "keep", "cs.*/eng.electrical label slug"

    domain = (row.get("domain") or "").strip()
    ecosystem = (row.get("ecosystem") or "").strip()
    name = (row.get("name") or "").strip()
    description = (row.get("description") or "")[:500]
    funder = (row.get("funder") or "").strip()

    # Build classification text
    domain_eco_text = f"{domain} {ecosystem}"
    full_text = f"{name} {description} {funder} {domain} {ecosystem}"

    # Domain/ecosystem keep signal
    if _FELLOWSHIP_KEEP_RE.search(domain_eco_text):
        return "keep", "domain/ecosystem CS/ECE keyword"

    # Full text keep signal
    if _FELLOWSHIP_KEEP_RE.search(full_text):
        return "keep", "name/description/funder CS/ECE keyword"

    # Clear delete signal
    if _FELLOWSHIP_DELETE_RE.search(full_text):
        return "delete", "non-CS/ECE field keyword"

    # Grants.gov rows with null domain default to delete
    data_source = (row.get("data_source") or "").strip()
    if data_source == "grants_gov_api" and not domain:
        return "delete", "grants_gov_api with no domain, no CS/ECE signal"

    # No signal at all — delete (when in doubt, delete)
    return "delete", "no CS/ECE signal found"


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------

def fetch_venues_with_labels() -> tuple[list[dict], dict[str, set[str]]]:
    """Return (venues_list, {venue_id: {slug, ...}})."""
    print("Fetching venues…")
    venues: list[dict] = []
    page = 0
    page_size = 1000
    while True:
        resp = (
            supabase.table("venues")
            .select("*")
            .range(page * page_size, (page + 1) * page_size - 1)
            .execute()
        )
        batch = resp.data or []
        venues.extend(batch)
        if len(batch) < page_size:
            break
        page += 1
    print(f"  Loaded {len(venues)} venues.")

    print("Fetching venue label slugs…")
    slug_map: dict[str, set[str]] = {v["id"]: set() for v in venues}
    resp = (
        supabase.rpc(
            "get_venue_label_slugs",
            {},
        ).execute()
    )
    # Fallback: manual join via venue_labels + taxonomy_label
    if not resp.data:
        vl_resp = supabase.table("venue_labels").select("venue_id,label_id").execute()
        label_ids = list({r["label_id"] for r in (vl_resp.data or [])})
        tl_map: dict[str, str] = {}
        if label_ids:
            for i in range(0, len(label_ids), 500):
                tl_resp = (
                    supabase.table("taxonomy_label")
                    .select("id,slug")
                    .in_("id", label_ids[i:i+500])
                    .execute()
                )
                for r in (tl_resp.data or []):
                    tl_map[r["id"]] = r["slug"]
        for row in (vl_resp.data or []):
            vid = row["venue_id"]
            lid = row["label_id"]
            if vid in slug_map and lid in tl_map:
                slug_map[vid].add(tl_map[lid])
    else:
        for row in resp.data:
            slug_map[row["venue_id"]] = set(row["slugs"] or [])

    return venues, slug_map


def fetch_fellowships_with_labels() -> tuple[list[dict], dict[str, set[str]]]:
    """Return (fellowships_list, {fellowship_id: {slug, ...}})."""
    print("Fetching fellowships…")
    fellowships: list[dict] = []
    page = 0
    page_size = 1000
    while True:
        resp = (
            supabase.table("fellowships")
            .select("*")
            .range(page * page_size, (page + 1) * page_size - 1)
            .execute()
        )
        batch = resp.data or []
        fellowships.extend(batch)
        if len(batch) < page_size:
            break
        page += 1
    print(f"  Loaded {len(fellowships)} fellowships/grants.")

    print("Fetching fellowship label slugs…")
    slug_map: dict[str, set[str]] = {f["id"]: set() for f in fellowships}
    fl_resp = supabase.table("fellowship_labels").select("fellowship_id,label_id").execute()
    label_ids = list({r["label_id"] for r in (fl_resp.data or [])})
    tl_map: dict[str, str] = {}
    if label_ids:
        for i in range(0, len(label_ids), 500):
            tl_resp = (
                supabase.table("taxonomy_label")
                .select("id,slug")
                .in_("id", label_ids[i:i+500])
                .execute()
            )
            for r in (tl_resp.data or []):
                tl_map[r["id"]] = r["slug"]
    for row in (fl_resp.data or []):
        fid = row["fellowship_id"]
        lid = row["label_id"]
        if fid in slug_map and lid in tl_map:
            slug_map[fid].add(tl_map[lid])

    return fellowships, slug_map


# ---------------------------------------------------------------------------
# Classify all entities
# ---------------------------------------------------------------------------

def classify_all(
    entity: str | None,
) -> dict:
    """
    Returns:
      {
        "venues": {"keep": [...], "delete": [...], "review": [...]},
        "fellowships": {"keep": [...], "delete": [...], "review": [...]},
      }
    Each item in the list is the original DB row dict augmented with a `_reason` key.
    """
    result: dict = {}

    if entity in (None, "venues"):
        venues, venue_slugs = fetch_venues_with_labels()
        buckets: dict[str, list] = {"keep": [], "delete": [], "review": []}
        for v in venues:
            slugs = venue_slugs.get(v["id"], set())
            decision, reason = classify_venue(v, slugs)
            buckets[decision].append({**v, "_reason": reason})
        result["venues"] = buckets

    if entity in (None, "fellowships"):
        fellowships, fel_slugs = fetch_fellowships_with_labels()
        buckets = {"keep": [], "delete": [], "review": []}
        for f in fellowships:
            slugs = fel_slugs.get(f["id"], set())
            decision, reason = classify_fellowship(f, slugs)
            buckets[decision].append({**f, "_reason": reason})
        result["fellowships"] = buckets

    return result


# ---------------------------------------------------------------------------
# Dry-run (Phase A)
# ---------------------------------------------------------------------------

def _write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fieldnames = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def run_dry_run(entity: str | None) -> dict:
    CLEANUP_DIR.mkdir(parents=True, exist_ok=True)
    classified = classify_all(entity)

    summary: dict = {"timestamp": datetime.now(timezone.utc).isoformat(), "entities": {}}

    if "venues" in classified:
        v = classified["venues"]
        _write_csv(CLEANUP_DIR / "venues_keep.csv", v["keep"])
        _write_csv(CLEANUP_DIR / "venues_delete.csv", v["delete"])
        _write_csv(CLEANUP_DIR / "venues_review.csv", v["review"])
        summary["entities"]["venues"] = {
            "keep": len(v["keep"]),
            "delete": len(v["delete"]),
            "review": len(v["review"]),
        }

        # Domain breakdown for delete bucket
        domain_counts: dict[str, int] = {}
        for row in v["delete"]:
            d = (row.get("domain") or "null").strip()
            domain_counts[d] = domain_counts.get(d, 0) + 1
        summary["entities"]["venues"]["delete_by_domain"] = domain_counts

        # Orphan paper estimate: count paper_venue links for to-delete venue IDs
        delete_ids = [r["id"] for r in v["delete"]]
        orphan_est = _estimate_orphan_papers(delete_ids)
        summary["orphan_papers_estimate"] = orphan_est

        # User follows estimate
        follows_est = _estimate_follows("venue", delete_ids)
        summary["venue_follows_affected"] = follows_est

    if "fellowships" in classified:
        f = classified["fellowships"]
        _write_csv(CLEANUP_DIR / "fellowships_keep.csv", f["keep"])
        _write_csv(CLEANUP_DIR / "fellowships_delete.csv", f["delete"])
        _write_csv(CLEANUP_DIR / "fellowships_review.csv", f["review"])
        summary["entities"]["fellowships"] = {
            "keep": len(f["keep"]),
            "delete": len(f["delete"]),
            "review": len(f["review"]),
        }
        del_ids = [r["id"] for r in f["delete"]]
        summary["fellowship_follows_affected"] = _estimate_follows("fellowship", del_ids)

    (CLEANUP_DIR / "summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )

    # Print summary
    print("\n=== Dry-run Summary ===")
    if "venues" in summary["entities"]:
        ve = summary["entities"]["venues"]
        print(f"Venues:      keep={ve['keep']}  delete={ve['delete']}  review={ve['review']}")
    if "fellowships" in summary["entities"]:
        fe = summary["entities"]["fellowships"]
        print(f"Fellowships: keep={fe['keep']}  delete={fe['delete']}  review={fe['review']}")
    if "orphan_papers_estimate" in summary:
        print(f"Papers (orphan after venue delete): ~{summary['orphan_papers_estimate']}")
    if "venue_follows_affected" in summary:
        print(f"User follows affected: ~{summary['venue_follows_affected']} venues"
              + (f", ~{summary.get('fellowship_follows_affected', 0)} fellowships"
                 if "fellowship_follows_affected" in summary else ""))
    print(f"\nOutput written to {CLEANUP_DIR}/")
    return summary


def _estimate_orphan_papers(delete_venue_ids: list[str]) -> int:
    if not delete_venue_ids:
        return 0
    try:
        resp = supabase.rpc(
            "count_orphan_papers_after_venue_delete",
            {"venue_ids": delete_venue_ids},
        ).execute()
        if resp.data:
            return resp.data
    except Exception:
        pass
    # Fallback: count paper_venue rows referencing to-delete venues
    count = 0
    for i in range(0, len(delete_venue_ids), 500):
        resp = (
            supabase.table("paper_venue")
            .select("paper_id", count="exact")
            .in_("venue_id", delete_venue_ids[i:i+500])
            .execute()
        )
        count += resp.count or 0
    return count


def _estimate_follows(item_type: str, delete_ids: list[str]) -> int:
    if not delete_ids:
        return 0
    table = "user_follows" if item_type == "venue" else "user_fellowship_follows"
    id_col = "venue_id" if item_type == "venue" else "fellowship_id"
    count = 0
    for i in range(0, len(delete_ids), 500):
        try:
            resp = (
                supabase.table(table)
                .select(id_col, count="exact")
                .in_(id_col, delete_ids[i:i+500])
                .execute()
            )
            count += resp.count or 0
        except Exception:
            pass
    return count


# ---------------------------------------------------------------------------
# Export backup (Phase B)
# ---------------------------------------------------------------------------

def run_export(backup_dir_arg: str, entity: str | None) -> None:
    backup_dir = Path(backup_dir_arg)
    backup_dir.mkdir(parents=True, exist_ok=True)

    classified = classify_all(entity)
    manifest: dict = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "git_sha": _git_sha(),
        "counts": {},
    }

    if "venues" in classified:
        rows = classified["venues"]["delete"]
        (backup_dir / "venues_delete.json").write_text(
            json.dumps(rows, indent=2, default=str), encoding="utf-8"
        )
        manifest["counts"]["venues_delete"] = len(rows)
        manifest["counts"]["venues_review"] = len(classified["venues"]["review"])

    if "fellowships" in classified:
        rows = classified["fellowships"]["delete"]
        (backup_dir / "fellowships_delete.json").write_text(
            json.dumps(rows, indent=2, default=str), encoding="utf-8"
        )
        manifest["counts"]["fellowships_delete"] = len(rows)

    (backup_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    print(f"Backup written to {backup_dir}/")
    print(json.dumps(manifest["counts"], indent=2))


def _git_sha() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=REPO_ROOT,
            stderr=subprocess.DEVNULL,
        ).decode().strip()
    except Exception:
        return "unknown"


# ---------------------------------------------------------------------------
# Execute (Phase C)
# ---------------------------------------------------------------------------

def run_execute(entity: str | None) -> None:
    classified = classify_all(entity)

    # --- 1. Pre-clean reminder_jobs ---
    print("Cleaning reminder_jobs…")
    _clean_reminder_jobs(classified)

    # --- 2. Delete fellowships ---
    if "fellowships" in classified:
        fel_ids = [r["id"] for r in classified["fellowships"]["delete"]]
        print(f"Deleting {len(fel_ids)} fellowships/grants…")
        _batch_delete("fellowships", "id", fel_ids)

    # --- 3. Delete venues (cascade handles child tables) ---
    if "venues" in classified:
        venue_ids = [r["id"] for r in classified["venues"]["delete"]]
        print(f"Deleting {len(venue_ids)} venues…")
        _batch_delete("venues", "id", venue_ids)

    # --- 4. Delete orphan papers ---
    print("Deleting orphan papers…")
    _delete_orphan_papers()

    # --- 5. Prune offline CSV files ---
    if "fellowships" in classified:
        surviving_ids = {
            r["id"] for r in classified["fellowships"]["keep"] + classified["fellowships"]["review"]
        }
        print("Pruning fellowships CSV…")
        _prune_fellowships_csv(surviving_ids)

    if "venues" in classified:
        keep_keys = {r.get("venue_key") for r in classified["venues"]["keep"] if r.get("venue_key")}
        review_keys = {r.get("venue_key") for r in classified["venues"]["review"] if r.get("venue_key")}
        surviving_keys = keep_keys | review_keys
        print("Pruning offline CSV files…")
        _prune_catalog_csv(surviving_keys)
        _prune_aliases_csv(surviving_keys)
        _prune_quarantine_csv(surviving_keys)
        _prune_conferences_db(surviving_keys)
        _prune_global_field_venues()

    # --- 6. Log sync run ---
    _log_sync_run(classified)

    print("\n=== Execute complete ===")
    _print_execute_summary(classified)


def _batch_delete(table: str, id_col: str, ids: list) -> None:
    deleted = 0
    for i in range(0, len(ids), BATCH_SIZE):
        batch = ids[i:i+BATCH_SIZE]
        supabase.table(table).delete().in_(id_col, batch).execute()
        deleted += len(batch)
        print(f"  {table}: deleted {deleted}/{len(ids)}", end="\r")
    print()


def _clean_reminder_jobs(classified: dict) -> None:
    if "venues" in classified:
        venue_ids = [r["id"] for r in classified["venues"]["delete"]]
        for i in range(0, len(venue_ids), BATCH_SIZE):
            batch = [str(x) for x in venue_ids[i:i+BATCH_SIZE]]
            supabase.table("reminder_jobs").delete().eq("item_type", "venue").in_("item_id", batch).execute()

    if "fellowships" in classified:
        fel_ids = [r["id"] for r in classified["fellowships"]["delete"]]
        for i in range(0, len(fel_ids), BATCH_SIZE):
            batch = [str(x) for x in fel_ids[i:i+BATCH_SIZE]]
            supabase.table("reminder_jobs").delete().eq("item_type", "fellowship").in_("item_id", batch).execute()


def _delete_orphan_papers() -> None:
    # Use a raw SQL approach via RPC; fall back to client-side identification
    try:
        supabase.rpc("delete_orphan_papers", {}).execute()
        return
    except Exception:
        pass
    # Fallback: fetch all paper_ids with at least one venue link, then delete papers not in that set
    try:
        resp = supabase.table("paper_venue").select("paper_id").execute()
        linked_ids = {r["paper_id"] for r in (resp.data or [])}
        all_papers_resp = supabase.table("paper").select("paper_id").execute()
        orphan_ids = [r["paper_id"] for r in (all_papers_resp.data or []) if r["paper_id"] not in linked_ids]
        if orphan_ids:
            print(f"  Deleting {len(orphan_ids)} orphan papers…")
            _batch_delete("paper", "paper_id", orphan_ids)
    except Exception as e:
        print(f"  Warning: could not delete orphan papers ({e}). Run manually.")


def _prune_catalog_csv(surviving_keys: set[str]) -> None:
    if not CATALOG_PATH.exists():
        return
    rows = _read_csv(CATALOG_PATH)
    kept = [r for r in rows if r.get("venue_key") in surviving_keys]
    _write_csv(CATALOG_PATH, kept)
    print(f"  catalog.csv: {len(rows)} -> {len(kept)} rows")


def _prune_aliases_csv(surviving_keys: set[str]) -> None:
    if not ALIASES_PATH.exists():
        return
    rows = _read_csv(ALIASES_PATH)
    kept = [r for r in rows if r.get("venue_key") in surviving_keys]
    _write_csv(ALIASES_PATH, kept)
    print(f"  aliases.csv: {len(rows)} -> {len(kept)} rows")


def _prune_quarantine_csv(surviving_keys: set[str]) -> None:
    if not QUARANTINE_PATH.exists():
        return
    rows = _read_csv(QUARANTINE_PATH)
    # quarantine.csv may use venue_key or a similar identifier
    kept = [r for r in rows if r.get("venue_key") in surviving_keys]
    _write_csv(QUARANTINE_PATH, kept)
    print(f"  quarantine.csv: {len(rows)} -> {len(kept)} rows")


def _prune_conferences_db(surviving_keys: set[str]) -> None:
    if not CONFERENCES_DB_PATH.exists():
        return
    rows = _read_csv(CONFERENCES_DB_PATH)
    # conferences_database.csv uses Acronym column; match case-insensitively against venue keys
    surviving_lower = {k.lower() for k in surviving_keys}
    kept = [
        r for r in rows
        if _conf_db_key(r) in surviving_lower
    ]
    _write_csv(CONFERENCES_DB_PATH, kept)
    print(f"  conferences_database.csv: {len(rows)} -> {len(kept)} rows")


def _conf_db_key(row: dict) -> str:
    """Derive a matchable key from a conferences_database.csv row."""
    acronym = (row.get("Acronym") or "").strip().lower()
    # Normalize: remove spaces, replace common separators
    return re.sub(r"[\s\-_]+", "-", acronym)


def _fellowships_csv_path() -> Path | None:
    for path in FELLOWSHIPS_CSV_CANDIDATES:
        if path.exists():
            return path
    return None


def _prune_fellowships_csv(surviving_ids: set[str]) -> None:
    path = _fellowships_csv_path()
    if not path:
        print("  fellowships.csv: not found (skipped)")
        return
    rows = _read_csv(path)
    kept = [r for r in rows if (r.get("id") or "").strip() in surviving_ids]
    _write_csv(path, kept)
    print(f"  {path.name}: {len(rows)} -> {len(kept)} rows")


def _prune_global_field_venues() -> None:
    """global_field_venues.csv is non-CS only — safe to replace with empty (CS/ECE subset)."""
    if not GLOBAL_FIELD_VENUES_PATH.exists():
        return
    rows = _read_csv(GLOBAL_FIELD_VENUES_PATH)
    # Keep only rows whose category contains CS/ECE signal
    kept = [r for r in rows if _FELLOWSHIP_KEEP_RE.search(r.get("category", ""))]
    _write_csv(GLOBAL_FIELD_VENUES_PATH, kept)
    print(f"  global_field_venues.csv: {len(rows)} -> {len(kept)} rows")


def _log_sync_run(classified: dict) -> None:
    total = sum(
        len(v) for buckets in classified.values() for v in buckets.values()
    )
    deleted = sum(
        len(buckets.get("delete", [])) for buckets in classified.values()
    )
    try:
        supabase.table("sync_runs").insert({
            "pipeline": "cleanup",
            "source": "prune_non_cs_ece",
            "status": "success",
            "records_scanned": total,
            "records_applied": deleted,
            "stats": json.dumps({
                entity: {k: len(v) for k, v in buckets.items()}
                for entity, buckets in classified.items()
            }),
        }).execute()
    except Exception as e:
        print(f"  Warning: could not log sync_run ({e})")


def _print_execute_summary(classified: dict) -> None:
    if "venues" in classified:
        v = classified["venues"]
        print(f"Venues:      deleted={len(v['delete'])}  kept={len(v['keep'])}  review={len(v['review'])}")
    if "fellowships" in classified:
        f = classified["fellowships"]
        print(f"Fellowships: deleted={len(f['delete'])}  kept={len(f['keep'])}  review={len(f['review'])}")


# ---------------------------------------------------------------------------
# CSV utility
# ---------------------------------------------------------------------------

def _read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Prune non-CS/ECE venues, fellowships, and grants from Rexive."
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="Audit only; write CSVs, no DB writes")
    mode.add_argument("--export", metavar="DIR", help="Export backup JSON to DIR before deletes")
    mode.add_argument("--execute", action="store_true", help="Execute DB + offline file cleanup")

    parser.add_argument(
        "--entity",
        choices=["venues", "fellowships"],
        default=None,
        help="Limit to a single entity type",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Skip interactive confirmation on --execute",
    )

    args = parser.parse_args()

    if args.dry_run:
        run_dry_run(args.entity)
    elif args.export:
        run_export(args.export, args.entity)
    elif args.execute:
        print("WARNING: This will DELETE rows from the production database.")
        print("Ensure you have run --export first to create a backup.")
        if not args.yes:
            confirm = input("Type 'yes' to continue: ").strip().lower()
            if confirm != "yes":
                print("Aborted.")
                sys.exit(0)
        run_execute(args.entity)


if __name__ == "__main__":
    main()
