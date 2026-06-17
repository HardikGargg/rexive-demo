#!/usr/bin/env python3
"""Prune venues to CS/ECE policy: API-trackable OR ranked untracked (A+/A/B conf, A+/A journals)."""
from __future__ import annotations

import csv
import io
import json
import os
import re
import sys
import time
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import httpx
import yaml
from dotenv import load_dotenv
from supabase import create_client

from _paths import REPO_ROOT, DEV_ROOT
ROOT = DEV_ROOT
load_dotenv(REPO_ROOT / "server" / ".env")

CATALOG = ROOT / "data" / "venues" / "catalog.csv"
ALIASES = ROOT / "data" / "venues" / "aliases.csv"
QUARANTINE = ROOT / "data" / "venues" / "quarantine.csv"
CONF_DB = ROOT / "conferences_database.csv"
CLEANUP = ROOT / "data" / "cleanup"
CCF_SUBS = ["AI", "CG", "CT", "DB", "DS", "HI", "MX", "NW", "SC", "SE"]

KEEP_DOMAINS = {"computer_science"}
DELETE_DOMAINS = {
    "medicine", "life_sciences", "physical_sciences", "business_economics",
    "management_logistics", "social_sciences", "humanities_arts", "law",
    "environmental_earth", "agriculture_food", "education", "multidisciplinary",
}
ECE_KEEP_RE = re.compile(
    r"electrical|electronics|electronic|communication|communications|telecom|"
    r"signal processing|vlsi|circuit|circuits|microelectronics|photonics|optics|"
    r"antenna|microwave|radar|embedded|fpga|asic|power electronics|solid-state|"
    r"semiconductor|nanoelectronics|computer engineering|\bece\b|\bee\b|"
    r"icc|globecom|iecon|ecoc|iscas|\bdac\b|isscc|edoc",
    re.I,
)
ECE_EXCLUDE_RE = re.compile(
    r"mechanical|mechatronics|civil|structural|biomedical|medicine|"
    r"\brobotics\b|aerospace|materials|composites|construction|chemical|"
    r"\benvironmental energy\b|applied energy",
    re.I,
)
CONF_UNTRACKED_TIERS = {"A+", "A*", "A", "B"}
JOURNAL_UNTRACKED_TIERS = {"A+", "A*", "A", "Q", "Q+", "Q1", "Q2"}


def norm_acronym(s: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", (s or "").upper())


def slug(s: str) -> str:
    return re.sub(r"[\s\-_]+", "-", (s or "").strip().lower())


def norm_tier(t: str) -> str:
    t = (t or "").strip().upper()
    if t in ("A STAR", "A-STAR"):
        return "A*"
    return t


CCF_CACHE = CLEANUP / "ccf_deadlines_index.json"
CCF_MIN_TITLES = 200


def _parse_ccf_yaml(text: str, titles: set[str], dblps: set[str]) -> None:
    items = yaml.safe_load(text) or []
    if isinstance(items, dict):
        items = [items]
    for it in items:
        if not isinstance(it, dict):
            continue
        t = norm_acronym(it.get("title", ""))
        if t:
            titles.add(t)
        d = (it.get("dblp") or "").split("/")[-1].lower()
        if d:
            dblps.add(d)


def _load_ccf_from_zip() -> tuple[set[str], set[str]]:
    """Single download — avoids GitHub REST rate limits."""
    titles: set[str] = set()
    dblps: set[str] = set()
    url = "https://codeload.github.com/ccfddl/ccf-deadlines/zip/refs/heads/main"
    print("  Fetching CCF-deadlines repo zip…")
    with httpx.Client(timeout=120, follow_redirects=True) as client:
        resp = client.get(url, headers={"User-Agent": "rexive-prune/1.0"})
        resp.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
            for name in zf.namelist():
                if "/conference/" not in name:
                    continue
                if not (name.endswith(".yml") or name.endswith(".yaml")):
                    continue
                _parse_ccf_yaml(zf.read(name).decode("utf-8", errors="replace"), titles, dblps)
    return titles, dblps


def load_ccf_sets() -> tuple[set[str], set[str]]:
    if CCF_CACHE.exists():
        cached = json.loads(CCF_CACHE.read_text(encoding="utf-8"))
        titles = set(cached.get("titles", []))
        dblps = set(cached.get("dblps", []))
        if len(titles) >= CCF_MIN_TITLES:
            print(f"  CCF index from cache: titles={len(titles)}")
            return titles, dblps

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    titles: set[str] = set()
    dblps: set[str] = set()

    if token:
        headers = {
            "User-Agent": "rexive-prune/1.0",
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
        }
        with httpx.Client(timeout=60, headers=headers) as client:
            for sub in CCF_SUBS:
                time.sleep(0.3)
                resp = client.get(
                    f"https://api.github.com/repos/ccfddl/ccf-deadlines/contents/conference/{sub}"
                )
                if resp.status_code != 200:
                    continue
                for fi in resp.json():
                    name = fi.get("name", "")
                    if not (name.endswith(".yml") or name.endswith(".yaml")):
                        continue
                    url = fi.get("download_url")
                    if not url:
                        continue
                    time.sleep(0.15)
                    raw = client.get(url)
                    if raw.status_code != 200:
                        continue
                    _parse_ccf_yaml(raw.text, titles, dblps)

    if len(titles) < CCF_MIN_TITLES:
        print("  GitHub API incomplete — falling back to repo zip download")
        titles, dblps = _load_ccf_from_zip()

    if len(titles) < CCF_MIN_TITLES:
        print(
            f"ERROR: CCF index too small ({len(titles)} titles).",
            file=sys.stderr,
        )
        sys.exit(1)

    CLEANUP.mkdir(parents=True, exist_ok=True)
    CCF_CACHE.write_text(
        json.dumps({"titles": sorted(titles), "dblps": sorted(dblps)}, indent=2),
        encoding="utf-8",
    )
    print(f"  CCF index built: titles={len(titles)} dblp={len(dblps)}")
    return titles, dblps


def ece_gate(row: dict) -> bool:
    text = " ".join(
        filter(
            None,
            [
                row.get("acronym", ""),
                row.get("full_name", ""),
                row.get("subfield", ""),
                row.get("website", ""),
                row.get("legacy_category", ""),
            ],
        )
    )
    has_keep = bool(ECE_KEEP_RE.search(text))
    has_exclude = bool(ECE_EXCLUDE_RE.search(text))
    if has_keep and has_exclude:
        return False  # ambiguous -> drop
    return has_keep


def in_cs_ece_scope(row: dict) -> bool:
    domain = (row.get("domain") or "").strip().lower()
    if domain in KEEP_DOMAINS:
        return True
    if domain in DELETE_DOMAINS:
        return False
    if domain == "engineering":
        return ece_gate(row)
    return False


def ccf_covered(row: dict, ccf_titles: set[str], ccf_dblps: set[str]) -> bool:
    if row.get("type") != "conference":
        return False
    ac = norm_acronym(row.get("acronym", ""))
    dblp = (row.get("dblp_key") or "").split("/")[-1].lower()
    return ac in ccf_titles or (bool(dblp) and dblp in ccf_dblps)


def api_trackable(row: dict, ccf_titles: set[str], ccf_dblps: set[str]) -> bool:
    """Venue can be synced via a structured external API (deadline or identity)."""
    if row.get("type") == "conference":
        return ccf_covered(row, ccf_titles, ccf_dblps)
    if row.get("type") == "journal":
        if row.get("submission_model") == "rolling":
            return True  # no deadline pipeline; OpenAlex catalog sync
        if (row.get("openalex_id") or "").strip():
            return True
        if (row.get("issn") or "").strip():
            return True
        if (row.get("dblp_key") or "").strip():
            return True
        # curated CS/ECE journals with official site — anchorable via OpenAlex
        if (row.get("website") or "").strip() and row.get("source_quality") in ("curated", "verified"):
            return True
    return False


def untracked_rank_ok(row: dict) -> bool:
    tier = norm_tier(row.get("rank_tier", ""))
    if row.get("type") == "conference":
        return tier in CONF_UNTRACKED_TIERS
    if row.get("type") == "journal":
        return tier in JOURNAL_UNTRACKED_TIERS
    return False


def should_keep(row: dict, ccf_titles: set[str], ccf_dblps: set[str]) -> tuple[bool, str]:
    if not in_cs_ece_scope(row):
        return False, f"out_of_scope:{row.get('domain')}"
    if api_trackable(row, ccf_titles, ccf_dblps):
        return True, "api_trackable"
    if untracked_rank_ok(row):
        return True, "untracked_ranked"
    return False, "untracked_low_rank"


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    dry_run = "--execute" not in sys.argv
    print("Loading CCF-deadlines index…")
    ccf_titles, ccf_dblps = load_ccf_sets()
    print(f"  CCF titles={len(ccf_titles)} dblp={len(ccf_dblps)}")

    rows = read_csv(CATALOG)
    kept, removed = [], []
    for row in rows:
        ok, reason = should_keep(row, ccf_titles, ccf_dblps)
        row = {**row, "_reason": reason}
        (kept if ok else removed).append(row)

    print(f"\nCatalog: {len(rows)} -> keep {len(kept)} delete {len(removed)}")
    print("Keep reasons:", Counter(r["_reason"] for r in kept))
    print("Delete reasons:", Counter(r["_reason"] for r in removed))
    print("Keep by type:", Counter(r["type"] for r in kept))

    CLEANUP.mkdir(parents=True, exist_ok=True)
    audit = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "dry_run": dry_run,
        "before": len(rows),
        "after": len(kept),
        "removed": len(removed),
        "keep_by_reason": dict(Counter(r["_reason"] for r in kept)),
        "delete_by_reason": dict(Counter(r["_reason"] for r in removed)),
    }
    (CLEANUP / "venue_policy_prune.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")

    removed_rows = [{k: v for k, v in r.items() if not k.startswith("_")} for r in removed]
    kept_rows = [{k: v for k, v in r.items() if not k.startswith("_")} for r in kept]
    write_csv(CLEANUP / "venues_policy_delete.csv", removed_rows)

    if dry_run:
        print("\nDry run only. Re-run with --execute to apply.")
        return

    surviving_keys = {r["venue_key"] for r in kept_rows}
    surviving_match = set(surviving_keys)
    for r in kept_rows:
        surviving_match.add(slug(r.get("acronym", "")))

    write_csv(CATALOG, kept_rows)
    if ALIASES.exists():
        write_csv(ALIASES, [r for r in read_csv(ALIASES) if r.get("venue_key") in surviving_keys])
    if QUARANTINE.exists():
        write_csv(QUARANTINE, [r for r in read_csv(QUARANTINE) if r.get("venue_key") in surviving_keys])
    if CONF_DB.exists():
        write_csv(
            CONF_DB,
            [r for r in read_csv(CONF_DB) if slug(r.get("Acronym", "")) in surviving_match],
        )

    sb = create_client(
        os.environ["SUPABASE_URL"],
        os.environ.get("SUPABASE_SERVICE_KEY") or os.environ["SUPABASE_SERVICE_ROLE_KEY"],
    )
    keep_keys = surviving_keys
    delete_ids: list[str] = []
    page = 0
    while True:
        batch = (
            sb.table("venues")
            .select("id,venue_key,acronym,type,domain,core_rank,ccf_tier,dblp_key,openalex_id,issn,website,field")
            .range(page * 1000, (page + 1) * 1000 - 1)
            .execute()
            .data
            or []
        )
        for v in batch:
            vk = v.get("venue_key") or ""
            if vk in keep_keys:
                continue
            delete_ids.append(v["id"])
        if len(batch) < 1000:
            break
        page += 1

    print(f"\nDeleting {len(delete_ids)} venues from DB…")
    for i in range(0, len(delete_ids), 200):
        sb.table("venues").delete().in_("id", delete_ids[i : i + 200]).execute()

    db_count = sb.table("venues").select("id", count="exact").execute().count
    print(f"Done. Catalog={len(kept_rows)} DB={db_count}")


if __name__ == "__main__":
    main()
