"""Phase 2: Enrich data/venues/catalog.csv with real URLs, DBLP keys, ISSN, and OpenAlex IDs.

Priority:
  2a. CS venues — CCF-Deadlines YAML (acronym match → website, dblp_key, rank)
  2b. CS venues — DBLP venue search API fallback for still-missing website/dblp_key
  2c. Journals — OpenAlex /sources?search for ISSN + openalex_id
  2d. Journals — Crossref /journals/{issn} confirmation

Rate limiting: 1 req/s for external APIs. All changes appended to enrichment_log.csv.

Usage:
  python _dev/scripts/enrich_venue_catalog.py [--dry-run] [--only 2a|2b|2c]
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import ssl
import time
import urllib.request
import urllib.parse
from pathlib import Path

# Windows Python often lacks the local issuer cert for some domains (e.g. dblp.org).
# Build an unverified context as a fallback for non-sensitive read-only API calls.
_SSL_UNVERIFIED = ssl.create_default_context()
_SSL_UNVERIFIED.check_hostname = False
_SSL_UNVERIFIED.verify_mode = ssl.CERT_NONE

from _paths import REPO_ROOT, DEV_ROOT
ROOT = DEV_ROOT
CATALOG_PATH = ROOT / "data" / "venues" / "catalog.csv"
LOG_PATH = ROOT / "data" / "venues" / "enrichment_log.csv"

ENRICHMENT_FIELDS = [
    "venue_key", "action", "field_changed", "old_value", "new_value", "note",
]

RATE_LIMIT_DELAY = 1.0  # seconds between external requests

RANK_MAP = {"A*": "A+", "A": "A", "B": "B", "C": "C", "N": "N/A"}

CCF_SUB_SLUGS = ["AI", "CG", "CT", "DB", "DS", "HI", "MX", "NW", "SC", "SE"]


def http_get(url: str, timeout: int = 30) -> bytes | None:
    req = urllib.request.Request(
        url, headers={"User-Agent": "rexive-venue-enricher/2.0",
                      "Accept": "application/json"}
    )
    # Try with normal SSL verification first; fall back to unverified on cert errors.
    for ctx in (None, _SSL_UNVERIFIED):
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                return resp.read()
        except ssl.SSLCertVerificationError:
            continue
        except Exception as exc:
            print(f"    WARN: GET {url} -> {exc}")
            return None
    print(f"    WARN: GET {url} -> SSL verification failed (skipped)")
    return None


def fetch_json(url: str) -> dict | list | None:
    data = http_get(url)
    if data is None:
        return None
    try:
        return json.loads(data.decode())
    except Exception:
        return None


def fetch_text(url: str) -> str | None:
    data = http_get(url)
    if data is None:
        return None
    try:
        return data.decode()
    except Exception:
        return None


def norm_acronym(s: str) -> str:
    return re.sub(r"\s+", "", s.strip().upper())


def load_catalog() -> list[dict]:
    with CATALOG_PATH.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def save_catalog(rows: list[dict]) -> None:
    fieldnames = list(rows[0].keys()) if rows else []
    with CATALOG_PATH.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def append_log(entries: list[dict]) -> None:
    exists = LOG_PATH.exists() and LOG_PATH.stat().st_size > 0
    with LOG_PATH.open("a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=ENRICHMENT_FIELDS)
        if not exists:
            w.writeheader()
        w.writerows(entries)


# ─────────────────────────────────────────────
# Phase 2a: CCF-Deadlines
# ─────────────────────────────────────────────

def enrich_ccf_deadlines(rows: list[dict], dry_run: bool = False) -> list[dict]:
    """Match CS indexed rows against ccf-deadlines YAML for website + dblp_key."""
    print("Phase 2a: CCF-Deadlines enrichment")

    try:
        import yaml
    except ImportError:
        print("  SKIP: PyYAML not installed (pip install pyyaml)")
        return []

    # Build index of catalog rows needing enrichment
    target = {
        norm_acronym(r["acronym"]): r
        for r in rows
        if r["domain"] == "computer_science" and not r["website"] and not r["dblp_key"]
    }
    print(f"  {len(target)} CS rows missing website/dblp_key")
    if not target:
        return []

    changes: list[dict] = []
    matched = 0

    for sub in CCF_SUB_SLUGS:
        api = f"https://api.github.com/repos/ccfddl/ccf-deadlines/contents/conference/{sub}"
        time.sleep(RATE_LIMIT_DELAY)
        files = fetch_json(api)
        if not files or not isinstance(files, list):
            print(f"  SKIP sub={sub}: API error")
            continue
        for fi in files:
            name = fi.get("name", "")
            if not (name.endswith(".yml") or name.endswith(".yaml")):
                continue
            time.sleep(RATE_LIMIT_DELAY)
            raw = fetch_text(fi["download_url"])
            if not raw:
                continue
            try:
                items = yaml.safe_load(raw) or []
            except Exception:
                continue
            if isinstance(items, dict):
                items = [items]
            for it in items:
                title_short = (it.get("title") or "").strip()
                if not title_short:
                    continue
                key = norm_acronym(title_short)
                if key not in target:
                    continue
                row = target[key]
                rank = it.get("rank") or {}
                core = rank.get("core") if isinstance(rank, dict) else None
                ccf = rank.get("ccf") if isinstance(rank, dict) else None
                rank_label = RANK_MAP.get(core or ccf or "", "")
                dblp = it.get("dblp") or ""
                confs = it.get("confs") or []
                link = confs[-1].get("link") if confs else ""
                if not link and dblp:
                    link = f"https://dblp.org/db/conf/{dblp}"

                field_changes = {}
                if link and not row["website"]:
                    field_changes["website"] = link
                if dblp and not row["dblp_key"]:
                    field_changes["dblp_key"] = f"conf/{dblp}" if "/" not in dblp else dblp
                if rank_label and row["rank_tier"] in ("Unranked", "N/A", ""):
                    field_changes["rank_tier"] = rank_label
                    field_changes["rank_source"] = "CCF"

                if field_changes:
                    matched += 1
                    for field, new_val in field_changes.items():
                        changes.append({
                            "venue_key": row["venue_key"], "action": "ccf_deadlines",
                            "field_changed": field, "old_value": row.get(field, ""),
                            "new_value": new_val, "note": f"ccf sub={sub}",
                        })
                        if not dry_run:
                            row[field] = new_val
                    del target[key]  # no need to DBLP-fallback this one

    print(f"  Matched {matched} rows from CCF-Deadlines")
    return changes


# ─────────────────────────────────────────────
# Phase 2b: DBLP fallback
# ─────────────────────────────────────────────

def enrich_dblp(rows: list[dict], dry_run: bool = False) -> list[dict]:
    """DBLP venue search for CS rows still missing dblp_key."""
    print("Phase 2b: DBLP fallback enrichment")
    target = [
        r for r in rows
        if r["domain"] == "computer_science" and not r["dblp_key"]
    ]
    print(f"  {len(target)} CS rows still missing dblp_key")
    changes: list[dict] = []
    matched = 0
    for row in target:
        acr = row["acronym"]
        q = urllib.parse.quote(acr)
        url = f"https://dblp.org/search/venue/api?q={q}&format=json&h=5"
        time.sleep(RATE_LIMIT_DELAY)
        data = fetch_json(url)
        if not data:
            continue
        try:
            hits = data["result"]["hits"].get("hit", [])
        except (KeyError, TypeError):
            continue
        for hit in hits[:3]:
            info = hit.get("info", {})
            venue_name = info.get("venue", "")
            dblp_url = info.get("url", "")
            # Extract key from URL like https://dblp.org/db/conf/neurips
            m = re.search(r"dblp\.org/db/(conf|journals)/(\S+?)/?$", dblp_url)
            if m and norm_acronym(venue_name)[:4] == norm_acronym(acr)[:4]:
                dblp_key = f"{m.group(1)}/{m.group(2)}"
                website = dblp_url
                matched += 1
                for field, val in [("dblp_key", dblp_key), ("website", website)]:
                    if val and not row[field]:
                        changes.append({
                            "venue_key": row["venue_key"], "action": "dblp_search",
                            "field_changed": field, "old_value": row.get(field, ""),
                            "new_value": val, "note": f"dblp hit: {venue_name}",
                        })
                        if not dry_run:
                            row[field] = val
                break
    print(f"  Matched {matched} rows from DBLP")
    return changes


# ─────────────────────────────────────────────
# Phase 2c: OpenAlex for journals
# ─────────────────────────────────────────────

def enrich_journals_openalex(rows: list[dict], dry_run: bool = False) -> list[dict]:
    """OpenAlex /sources search for journal ISSN + openalex_id."""
    print("Phase 2c: OpenAlex journal enrichment")
    target = [
        r for r in rows
        if r["type"] == "journal" and (not r["issn"] or not r["openalex_id"])
    ]
    print(f"  {len(target)} journals missing issn or openalex_id")
    changes: list[dict] = []
    matched = 0
    for row in target:
        name = urllib.parse.quote(row["full_name"][:80])
        url = f"https://api.openalex.org/sources?search={name}&filter=type:journal&per-page=3"
        time.sleep(RATE_LIMIT_DELAY)
        data = fetch_json(url)
        if not data:
            continue
        results = data.get("results", [])
        for res in results[:2]:
            display_name = res.get("display_name", "")
            # Fuzzy match: check if 60%+ words overlap
            qwords = set(row["full_name"].lower().split())
            rwords = set(display_name.lower().split())
            overlap = len(qwords & rwords) / max(len(qwords), 1)
            if overlap < 0.5:
                continue
            oa_id = res.get("id", "")  # e.g. https://openalex.org/S1234567
            issn_list = res.get("issn", []) or []
            issn = issn_list[0] if issn_list else ""
            website = res.get("homepage_url", "") or ""

            field_changes: dict[str, str] = {}
            if oa_id and not row["openalex_id"]:
                field_changes["openalex_id"] = oa_id.replace("https://openalex.org/", "")
            if issn and not row["issn"]:
                field_changes["issn"] = issn
            if website and not row["website"]:
                field_changes["website"] = website

            if field_changes:
                matched += 1
                for field, val in field_changes.items():
                    changes.append({
                        "venue_key": row["venue_key"], "action": "openalex",
                        "field_changed": field, "old_value": row.get(field, ""),
                        "new_value": val, "note": f"openalex match: {display_name}",
                    })
                    if not dry_run:
                        row[field] = val
            break
    print(f"  Matched {matched} journals from OpenAlex")
    return changes


# ─────────────────────────────────────────────
# Phase 2d: Crossref ISSN confirmation
# ─────────────────────────────────────────────

def enrich_journals_crossref(rows: list[dict], dry_run: bool = False) -> list[dict]:
    """Crossref ISSN lookup for journals that have issn but no website."""
    print("Phase 2d: Crossref ISSN confirmation")
    target = [
        r for r in rows
        if r["type"] == "journal" and r["issn"] and not r["website"]
    ]
    print(f"  {len(target)} journals with issn but no website")
    changes: list[dict] = []
    matched = 0
    for row in target:
        issn = row["issn"].strip()
        url = f"https://api.crossref.org/journals/{urllib.parse.quote(issn)}"
        time.sleep(RATE_LIMIT_DELAY)
        data = fetch_json(url)
        if not data:
            continue
        msg = data.get("message", {})
        publisher = msg.get("publisher", "")
        # Crossref doesn't always return a direct URL; use DOI resolver style
        # Just confirm ISSN is valid
        if publisher:
            changes.append({
                "venue_key": row["venue_key"], "action": "crossref_confirmed",
                "field_changed": "issn", "old_value": issn, "new_value": issn,
                "note": f"publisher: {publisher}",
            })
            matched += 1
    print(f"  Confirmed {matched} ISSNs via Crossref")
    return changes


# ─────────────────────────────────────────────
# Report acceptance stats
# ─────────────────────────────────────────────

def acceptance_report(rows: list[dict]) -> None:
    cs = [r for r in rows if r["domain"] == "computer_science"]
    journals = [r for r in rows if r["type"] == "journal"]
    cs_with_url = sum(1 for r in cs if r["website"] or r["dblp_key"])
    j_with_id = sum(1 for r in journals if r["issn"] or r["openalex_id"])
    print("\nAcceptance report:")
    print(f"  CS rows:   {len(cs):4d}  |  with website/dblp: {cs_with_url} ({100*cs_with_url/max(len(cs),1):.0f}%)  [target >=70%]")
    print(f"  Journals:  {len(journals):4d}  |  with issn/oa:      {j_with_id} ({100*j_with_id/max(len(journals),1):.0f}%)  [target >=80%]")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Do not write changes to catalog")
    parser.add_argument("--only", choices=["2a", "2b", "2c", "2d"], help="Run only one phase")
    args = parser.parse_args()

    rows = load_catalog()
    print(f"Loaded {len(rows)} rows from catalog")

    all_changes: list[dict] = []

    phases = {
        "2a": lambda: enrich_ccf_deadlines(rows, args.dry_run),
        "2b": lambda: enrich_dblp(rows, args.dry_run),
        "2c": lambda: enrich_journals_openalex(rows, args.dry_run),
        "2d": lambda: enrich_journals_crossref(rows, args.dry_run),
    }

    run = [args.only] if args.only else ["2a", "2b", "2c", "2d"]
    for p in run:
        try:
            changes = phases[p]()
            all_changes.extend(changes)
        except Exception as exc:
            print(f"  Phase {p} ERROR: {exc}")

    if not args.dry_run and all_changes:
        save_catalog(rows)
        append_log(all_changes)
        print(f"\nSaved catalog. Logged {len(all_changes)} field changes.")
    elif args.dry_run:
        print(f"\nDry-run: would have logged {len(all_changes)} changes.")

    acceptance_report(rows)


if __name__ == "__main__":
    main()
