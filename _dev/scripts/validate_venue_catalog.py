"""Phase 5: Validate data/venues/catalog.csv and produce a JSON report.

Exit code 0 if all checks pass (0 errors), non-zero if errors found.
Warnings are informational only and do not affect exit code.

Checks:
  - Required fields present per type
  - No duplicate venue_key
  - No duplicate acronym across same domain (warn on cross-domain collision)
  - No placeholder URLs (iiti.ac.in / researchconferences.in / academicsconference.com)
  - ISSN format valid for journals (XXXX-XXXX)
  - rank_tier in allowed set
  - domain exists in domains.csv
  - Orphan aliases (alias venue_key not in catalog)
  - Summary stats by domain / type / source_quality

Usage:
  python _dev/scripts/validate_venue_catalog.py [--strict]
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

from _paths import REPO_ROOT, DEV_ROOT
ROOT = DEV_ROOT
CATALOG_PATH = ROOT / "data" / "venues" / "catalog.csv"
ALIASES_PATH = ROOT / "data" / "venues" / "aliases.csv"
DOMAINS_PATH = ROOT / "data" / "venues" / "domains.csv"
REPORT_PATH = ROOT / "data" / "venues" / "validation_report.json"

ALLOWED_TYPES = {"conference", "journal"}
ALLOWED_RANK_TIERS = {"A+", "A", "B", "C", "N/A", "Unranked", ""}
PLACEHOLDER_PATTERNS = [
    "iiti.ac.in",
    "researchconferences.in",
    "academicsconference.com",
    "people.iiti",
]
ISSN_RE = re.compile(r"^\d{4}-\d{3}[\dXx]$")

REQUIRED_ALWAYS = ["venue_key", "acronym", "full_name", "type", "domain",
                   "source_quality", "source"]
REQUIRED_JOURNAL = ["issn"]  # soft-required (warning if missing post-enrichment)


def load_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def is_placeholder(url: str) -> bool:
    return any(p in url for p in PLACEHOLDER_PATTERNS)


def validate(strict: bool = False) -> dict:
    errors: list[str] = []
    warnings: list[str] = []

    catalog = load_csv(CATALOG_PATH)
    aliases = load_csv(ALIASES_PATH)
    domains_rows = load_csv(DOMAINS_PATH)

    if not catalog:
        errors.append("catalog.csv is empty or missing")
        return _report(errors, warnings, catalog, aliases)

    # Build valid domain slugs
    valid_domains = {r["domain_slug"] for r in domains_rows}

    # ── Required field checks ──────────────────────────────────────────────
    for i, row in enumerate(catalog, start=2):
        vk = row.get("venue_key", "")
        for field in REQUIRED_ALWAYS:
            if not row.get(field, "").strip():
                errors.append(f"Row {i} ({vk}): missing required field '{field}'")

    # ── Duplicate venue_key ────────────────────────────────────────────────
    seen_keys: dict[str, int] = {}
    for i, row in enumerate(catalog, start=2):
        vk = row.get("venue_key", "")
        if vk in seen_keys:
            errors.append(f"Row {i}: duplicate venue_key '{vk}' (first at row {seen_keys[vk]})")
        else:
            seen_keys[vk] = i

    # ── Duplicate acronym (same domain = error; cross-domain = warn) ───────
    acr_domain: dict[str, tuple[str, str]] = {}  # normalized_acr → (venue_key, domain)
    for row in catalog:
        na = re.sub(r"[^A-Za-z0-9]", "", row.get("acronym", "")).upper()
        dom = row.get("domain", "")
        vk = row.get("venue_key", "")
        if na and na != "NA":
            if na in acr_domain:
                prev_vk, prev_dom = acr_domain[na]
                if prev_dom == dom:
                    errors.append(f"Duplicate acronym '{na}' in domain '{dom}': {prev_vk} vs {vk}")
                else:
                    warnings.append(f"Acronym '{na}' appears in both '{prev_dom}' ({prev_vk}) and '{dom}' ({vk})")
            else:
                acr_domain[na] = (vk, dom)

    # ── Placeholder URLs ───────────────────────────────────────────────────
    for row in catalog:
        url = row.get("website", "")
        if url and is_placeholder(url):
            errors.append(f"Placeholder URL in {row['venue_key']}: {url}")

    # ── type enum ─────────────────────────────────────────────────────────
    for row in catalog:
        t = row.get("type", "")
        if t not in ALLOWED_TYPES:
            errors.append(f"{row.get('venue_key')}: invalid type '{t}'")

    # ── rank_tier enum ────────────────────────────────────────────────────
    for row in catalog:
        rt = row.get("rank_tier", "")
        if rt not in ALLOWED_RANK_TIERS:
            warnings.append(f"{row.get('venue_key')}: unexpected rank_tier '{rt}'")

    # ── domain exists in domains.csv ──────────────────────────────────────
    if valid_domains:
        for row in catalog:
            d = row.get("domain", "")
            if d and d not in valid_domains:
                errors.append(f"{row.get('venue_key')}: domain '{d}' not in domains.csv")

    # ── ISSN format for journals ──────────────────────────────────────────
    for row in catalog:
        if row.get("type") == "journal":
            issn = row.get("issn", "")
            if issn and not ISSN_RE.match(issn):
                warnings.append(f"{row.get('venue_key')}: malformed ISSN '{issn}'")

    # ── Orphan aliases ────────────────────────────────────────────────────
    catalog_keys = set(seen_keys.keys())
    for al in aliases:
        vk = al.get("venue_key", "")
        if vk and vk not in catalog_keys:
            warnings.append(f"Orphan alias '{al.get('alias')}' → missing venue_key '{vk}'")

    return _report(errors, warnings, catalog, aliases)


def _report(errors: list[str], warnings: list[str], catalog: list[dict], aliases: list[dict]) -> dict:
    # Summary stats
    domain_counts: dict[str, int] = {}
    type_counts: dict[str, int] = {}
    sq_counts: dict[str, int] = {}
    for row in catalog:
        d = row.get("domain", "unknown")
        t = row.get("type", "unknown")
        sq = row.get("source_quality", "unknown")
        domain_counts[d] = domain_counts.get(d, 0) + 1
        type_counts[t] = type_counts.get(t, 0) + 1
        sq_counts[sq] = sq_counts.get(sq, 0) + 1

    total = len(catalog)
    cs = domain_counts.get("computer_science", 0)
    journals = type_counts.get("journal", 0)
    cs_with_url = sum(
        1 for r in catalog
        if r.get("domain") == "computer_science" and (r.get("website") or r.get("dblp_key"))
    )
    j_with_id = sum(
        1 for r in catalog
        if r.get("type") == "journal" and (r.get("issn") or r.get("openalex_id"))
    )

    alias_count = len(aliases)
    # Count aliases covering distinct venue_keys (excluding auto-generated single-char ones)
    alias_keys = {a["venue_key"] for a in aliases if len(a.get("alias", "")) > 3}

    report = {
        "total_rows": total,
        "errors": errors,
        "error_count": len(errors),
        "warnings": warnings,
        "warning_count": len(warnings),
        "stats": {
            "by_domain": dict(sorted(domain_counts.items(), key=lambda x: -x[1])),
            "by_type": type_counts,
            "by_source_quality": sq_counts,
            "cs_share_pct": round(100 * cs / total, 1) if total else 0,
            "cs_rows_with_url_or_dblp": cs_with_url,
            "cs_url_coverage_pct": round(100 * cs_with_url / max(cs, 1), 1),
            "journal_rows": journals,
            "journals_with_issn_or_oa": j_with_id,
            "journal_id_coverage_pct": round(100 * j_with_id / max(journals, 1), 1),
            "alias_count": alias_count,
            "aliased_venue_keys": len(alias_keys),
        },
        "acceptance": {
            "placeholder_urls_in_catalog": sum(
                1 for r in catalog if r.get("website") and
                any(p in r["website"] for p in PLACEHOLDER_PATTERNS)
            ),
            "rows_missing_required_fields": sum(
                1 for r in catalog
                if not all(r.get(f, "").strip() for f in
                           ["venue_key", "acronym", "full_name", "type", "domain", "source_quality"])
            ),
            "cs_url_target_met": (100 * cs_with_url / max(cs, 1)) >= 70,
            "journal_id_target_met": (100 * j_with_id / max(journals, 1)) >= 80,
            "alias_target_met": alias_count >= 50,
            "cs_share_target_met": (100 * cs / total) <= 35 if total else False,
        },
    }
    return report


def print_report(report: dict) -> None:
    print(f"\n{'='*60}")
    print(f"Venue Catalog Validation Report")
    print(f"{'='*60}")
    print(f"Total rows: {report['total_rows']}")
    print(f"Errors:   {report['error_count']}")
    print(f"Warnings: {report['warning_count']}")

    if report["errors"]:
        print("\nERRORS:")
        for e in report["errors"][:20]:
            print(f"  [ERROR] {e}")
        if len(report["errors"]) > 20:
            print(f"  ... and {len(report['errors'])-20} more")

    if report["warnings"]:
        print("\nWARNINGS:")
        for w in report["warnings"][:20]:
            print(f"  [WARN]  {w}")
        if len(report["warnings"]) > 20:
            print(f"  ... and {len(report['warnings'])-20} more")

    s = report["stats"]
    print("\nDomain distribution:")
    for d, c in s["by_domain"].items():
        pct = 100 * c / max(report["total_rows"], 1)
        print(f"  {c:4d} ({pct:4.1f}%)  {d}")

    print(f"\nBy type: {s['by_type']}")
    print(f"By source_quality: {s['by_source_quality']}")

    print("\nAcceptance criteria:")
    ac = report["acceptance"]
    print(f"  Placeholder URLs in catalog:   {ac['placeholder_urls_in_catalog']}  (must be 0)")
    print(f"  Rows missing required fields:  {ac['rows_missing_required_fields']}  (must be 0)")
    print(f"  CS URL coverage:               {s['cs_url_coverage_pct']}%  [target >=70%] {'PASS' if ac['cs_url_target_met'] else 'FAIL'}")
    print(f"  Journal ID coverage:           {s['journal_id_coverage_pct']}%  [target >=80%] {'PASS' if ac['journal_id_target_met'] else 'FAIL'}")
    print(f"  Aliases (>=50):                {s['alias_count']}  {'PASS' if ac['alias_target_met'] else 'FAIL'}")
    print(f"  CS share (<=35%):              {s['cs_share_pct']}%  {'PASS' if ac['cs_share_target_met'] else 'FAIL'}")

    verdict = "PASS" if report["error_count"] == 0 else "FAIL"
    print(f"\nOverall: {verdict} ({report['error_count']} errors, {report['warning_count']} warnings)")
    print(f"{'='*60}\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict", action="store_true",
                        help="Treat warnings as errors")
    args = parser.parse_args()

    report = validate(strict=args.strict)
    print_report(report)

    with REPORT_PATH.open("w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(f"Report written to {REPORT_PATH}")

    error_count = report["error_count"]
    if args.strict:
        error_count += report["warning_count"]

    sys.exit(0 if error_count == 0 else 1)


if __name__ == "__main__":
    main()
