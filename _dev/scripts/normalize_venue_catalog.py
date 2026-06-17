"""Phase 1: Normalize legacy conferences_database.csv → data/venues/ structure.

Reads conferences_database.legacy.csv (or conferences_database.csv as fallback),
parses ranks, infers type, maps categories to domains, assigns source_quality,
generates venue_key slugs, deduplicates, quarantines low-confidence rows, and
writes data/venues/catalog.csv, domains.csv, quarantine.csv, aliases.csv (stub),
and enrichment_log.csv.
"""

from __future__ import annotations

import csv
import json
import re
import shutil
from pathlib import Path

from _paths import REPO_ROOT, DEV_ROOT
ROOT = DEV_ROOT
LEGACY_CSV = ROOT / "conferences_database.legacy.csv"
CSV_PATH = ROOT / "conferences_database.csv"
OUT_DIR = ROOT / "data" / "venues"

CATALOG_FIELDS = [
    "venue_key", "acronym", "full_name", "type", "domain", "subfield",
    "rank_tier", "rank_source", "website", "issn", "dblp_key", "openalex_id",
    "country_scope", "submission_model", "source", "source_quality",
    "legacy_category", "notes",
]

ALIASES_FIELDS = ["venue_key", "alias", "normalized_alias"]

QUARANTINE_FIELDS = [
    "venue_key", "acronym", "full_name", "type", "domain", "subfield",
    "rank_tier", "rank_source", "website", "source", "source_quality",
    "legacy_category", "quarantine_reason",
]

ENRICHMENT_FIELDS = [
    "venue_key", "action", "field_changed", "old_value", "new_value", "note",
]

DOMAINS_TAXONOMY = [
    ("medicine", "Medicine & Health Sciences", "oncology", "Oncology"),
    ("medicine", "Medicine & Health Sciences", "cardiology", "Cardiology"),
    ("medicine", "Medicine & Health Sciences", "neurology", "Neurology"),
    ("medicine", "Medicine & Health Sciences", "general", "General Medicine"),
    ("life_sciences", "Life Sciences & Biology", "genomics", "Genomics & Molecular Biology"),
    ("life_sciences", "Life Sciences & Biology", "ecology", "Ecology & Evolution"),
    ("life_sciences", "Life Sciences & Biology", "bioinformatics", "Bioinformatics"),
    ("life_sciences", "Life Sciences & Biology", "general", "General Biology"),
    ("physical_sciences", "Physical Sciences & Mathematics", "physics", "Physics"),
    ("physical_sciences", "Physical Sciences & Mathematics", "chemistry", "Chemistry"),
    ("physical_sciences", "Physical Sciences & Mathematics", "mathematics", "Mathematics"),
    ("physical_sciences", "Physical Sciences & Mathematics", "astronomy", "Astronomy & Space Science"),
    ("engineering", "Engineering & Technology", "electrical", "Electrical & Electronics"),
    ("engineering", "Engineering & Technology", "mechanical", "Mechanical & Aerospace"),
    ("engineering", "Engineering & Technology", "biomedical", "Biomedical Engineering"),
    ("engineering", "Engineering & Technology", "general", "General Engineering"),
    ("computer_science", "Computer Science", "ai_ml", "AI & Machine Learning"),
    ("computer_science", "Computer Science", "systems", "Systems & Networking"),
    ("computer_science", "Computer Science", "security", "Security & Cryptography"),
    ("computer_science", "Computer Science", "databases", "Databases & Information Systems"),
    ("computer_science", "Computer Science", "hci", "Human-Computer Interaction"),
    ("computer_science", "Computer Science", "theory", "Theory & Algorithms"),
    ("computer_science", "Computer Science", "se", "Software Engineering"),
    ("computer_science", "Computer Science", "cv", "Computer Vision & Graphics"),
    ("computer_science", "Computer Science", "general", "General / Other"),
    ("business_economics", "Business & Economics", "economics", "Economics"),
    ("business_economics", "Business & Economics", "finance", "Finance"),
    ("business_economics", "Business & Economics", "management", "Management"),
    ("management_logistics", "Management & Logistics", "operations", "Operations Research"),
    ("management_logistics", "Management & Logistics", "supply_chain", "Supply Chain & Logistics"),
    ("social_sciences", "Social Sciences", "sociology", "Sociology"),
    ("social_sciences", "Social Sciences", "psychology", "Psychology"),
    ("social_sciences", "Social Sciences", "political_science", "Political Science"),
    ("social_sciences", "Social Sciences", "geography", "Geography"),
    ("humanities_arts", "Humanities & Arts", "literature", "Literature & Linguistics"),
    ("humanities_arts", "Humanities & Arts", "history", "History"),
    ("humanities_arts", "Humanities & Arts", "philosophy", "Philosophy"),
    ("humanities_arts", "Humanities & Arts", "arts", "Arts & Fine Arts"),
    ("law", "Law & Legal Studies", "general", "General Law"),
    ("environmental_earth", "Environmental & Earth Sciences", "earth", "Earth Sciences"),
    ("environmental_earth", "Environmental & Earth Sciences", "climate", "Climate & Atmospheric Science"),
    ("environmental_earth", "Environmental & Earth Sciences", "ecology_env", "Environmental Ecology"),
    ("agriculture_food", "Agriculture & Food Sciences", "crop", "Crop & Soil Science"),
    ("agriculture_food", "Agriculture & Food Sciences", "food_tech", "Food Science & Technology"),
    ("agriculture_food", "Agriculture & Food Sciences", "animal", "Animal Science"),
    ("education", "Education", "general", "General Education"),
    ("multidisciplinary", "Multidisciplinary", "general", "Multidisciplinary"),
]

# Legacy Category → (domain_slug, subfield_slug)
CATEGORY_MAP: dict[str, tuple[str, str]] = {
    "Computer Science - Artificial Intelligence & ML": ("computer_science", "ai_ml"),
    "Computer Science - Systems & Networking": ("computer_science", "systems"),
    "Computer Science - Security & Cryptography": ("computer_science", "security"),
    "Computer Science - Databases & Information Systems": ("computer_science", "databases"),
    "Computer Science - Human-Computer Interaction": ("computer_science", "hci"),
    "Computer Science - Theoretical & Algorithms": ("computer_science", "theory"),
    "Computer Science - Software Engineering & Programming": ("computer_science", "se"),
    "Computer Science - Computer Vision & Graphics": ("computer_science", "cv"),
    "Computer Science - General / Other": ("computer_science", "general"),
    "Medicine & Health Sciences": ("medicine", "general"),
    "Life Sciences & Biology": ("life_sciences", "general"),
    "Physical Sciences & Mathematics": ("physical_sciences", "physics"),
    "Engineering & Technology": ("engineering", "general"),
    "Business & Economics": ("business_economics", "economics"),
    "Management & Logistics": ("management_logistics", "operations"),
    "Social Sciences & Humanities": ("social_sciences", "sociology"),
    "Arts & Humanities": ("humanities_arts", "arts"),
    "Law & Legal Studies": ("law", "general"),
    "Environmental & Earth Sciences": ("environmental_earth", "earth"),
    "Agriculture & Food Sciences": ("agriculture_food", "crop"),
    "Education": ("education", "general"),
    "Multidisciplinary": ("multidisciplinary", "general"),
}

# Sources classified as low_confidence → quarantine
QUARANTINE_SOURCES = {
    "Academics Conference Network",
    "Research Conferences India",
    "Clarivate CPCI product page",
}

# Known fake/placeholder URL patterns
PLACEHOLDER_PATTERNS = [
    "people.iiti.ac.in",
    "iiti.ac.in",
    "researchconferences.in",
    "academicsconference.com",
]

IIT_LINK_PREFIX = "http://people.iiti.ac.in"


def is_placeholder_url(url: str) -> bool:
    return any(p in url for p in PLACEHOLDER_PATTERNS)


def parse_rank(title: str) -> tuple[str, str, str]:
    """Extract rank_tier, rank_source, and cleaned full_name from legacy Title."""
    # "(Journal, Rank A+)" or "(Rank A+)" or "(Rank A)"
    m = re.search(r"\((?:Journal,\s*)?Rank\s+([A-Za-z+*]+)\)", title)
    rank_tier = "Unranked"
    rank_source = ""
    clean = title.strip()
    if m:
        raw_rank = m.group(1).strip()
        rank_tier = {"A*": "A+"}.get(raw_rank, raw_rank)
        clean = re.sub(r"\s*\((?:Journal,\s*)?Rank\s+[A-Za-z+*]+\)", "", clean).strip()
    return rank_tier, rank_source, clean


def infer_type(title: str, acronym: str) -> str:
    journal_signals = [
        "journal", "transactions", "letters", "review", "proceedings of the",
        "annals", "bulletin", "magazine", "quarterly", "gazette",
    ]
    t = title.lower()
    if "(journal" in t:
        return "journal"
    if any(s in t for s in journal_signals):
        return "journal"
    return "conference"


def source_quality(source: str) -> str:
    if source in QUARANTINE_SOURCES:
        return "low_confidence"
    if source.startswith("Rexive Non-CS Top 20"):
        return "verified"
    if source.startswith("Rexive Curated") or source == "CCF-Deadlines":
        return "curated"
    if source == "IIT Indore CSE List":
        return "indexed"
    if source.startswith("Google Scholar"):
        return "indexed"
    if source.startswith("Rexive Global Field Catalog"):
        return "curated"
    return "curated"


def submission_model(venue_type: str, date_str: str) -> str:
    d = (date_str or "").lower()
    if "continuous" in d or "rolling" in d:
        return "rolling"
    if "annual" in d or "biannual" in d or "biennial" in d:
        return "annual_cfp"
    return "unknown"


def slugify(text: str) -> str:
    """Produce a stable lowercase slug from acronym or title."""
    s = text.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    s = s.strip("-")
    return s or "venue"


def make_venue_key(acronym: str, full_name: str, seen_keys: set[str]) -> str:
    base = slugify(acronym) if acronym and acronym != "N/A" else slugify(full_name[:40])
    key = base
    suffix = 2
    while key in seen_keys:
        key = f"{base}-{suffix}"
        suffix += 1
    seen_keys.add(key)
    return key


def rank_source_from_legacy(source: str, rank_tier: str) -> str:
    if rank_tier in ("A+", "A", "B", "C") and source == "IIT Indore CSE List":
        return "CORE"
    if source == "CCF-Deadlines":
        return "CCF"
    if source.startswith("Google Scholar"):
        return "Google Scholar h5"
    if source.startswith("Rexive"):
        return "Manual"
    return ""


def main() -> None:
    src = LEGACY_CSV if LEGACY_CSV.exists() else CSV_PATH
    print(f"Reading {src}")
    with src.open(encoding="utf-8", newline="") as f:
        raw_rows = list(csv.DictReader(f))
    print(f"  {len(raw_rows)} raw rows")

    catalog_rows: list[dict] = []
    quarantine_rows: list[dict] = []
    enrichment_log: list[dict] = []
    seen_keys: set[str] = set()
    # Track acronyms for dedup; keep highest-quality row
    seen_acronyms: dict[str, dict] = {}

    quality_order = {"verified": 0, "curated": 1, "indexed": 2, "low_confidence": 3}

    def log(venue_key: str, action: str, field: str, old: str, new: str, note: str = "") -> None:
        enrichment_log.append({
            "venue_key": venue_key, "action": action, "field_changed": field,
            "old_value": old, "new_value": new, "note": note,
        })

    for raw in raw_rows:
        acronym = raw.get("Acronym", "").strip()
        legacy_title = raw.get("Title", "").strip()
        link = raw.get("Link", "").strip()
        location = raw.get("Location", "").strip()
        date_str = raw.get("Date", "").strip()
        source = raw.get("Source", "").strip()
        category = raw.get("Category", "").strip()

        sq = source_quality(source)

        rank_tier, _, full_name = parse_rank(legacy_title)
        if not full_name:
            full_name = legacy_title

        venue_type = infer_type(legacy_title, acronym)
        domain, subfield = CATEGORY_MAP.get(category, ("multidisciplinary", "general"))

        # Clear placeholder URLs
        website = link
        if is_placeholder_url(link):
            website = ""
            log("__pending__", "clear_url", "website", link, "", "IIT placeholder removed")

        rs = rank_source_from_legacy(source, rank_tier)
        sub_model = submission_model(venue_type, date_str)

        row = {
            "venue_key": "",  # assigned below
            "acronym": acronym,
            "full_name": full_name,
            "type": venue_type,
            "domain": domain,
            "subfield": subfield,
            "rank_tier": rank_tier,
            "rank_source": rs,
            "website": website,
            "issn": "",
            "dblp_key": "",
            "openalex_id": "",
            "country_scope": "Global",
            "submission_model": sub_model,
            "source": source,
            "source_quality": sq,
            "legacy_category": category,
            "notes": "",
        }

        # Quarantine low_confidence
        if sq == "low_confidence":
            vk = make_venue_key(acronym, full_name, seen_keys)
            row["venue_key"] = vk
            q = {k: row.get(k, "") for k in QUARANTINE_FIELDS if k != "quarantine_reason"}
            q["quarantine_reason"] = f"low_confidence source: {source}"
            quarantine_rows.append(q)
            continue

        # Fix N/A acronyms
        if not acronym or acronym == "N/A":
            derived = re.sub(r"\s+", "", full_name.split()[0] if full_name else "UNK").upper()
            row["notes"] = f"acronym derived from title: {derived}"
            row["acronym"] = derived
            acronym = derived

        # Deduplicate by normalized acronym
        norm_acr = re.sub(r"[^A-Za-z0-9]", "", acronym).upper()
        if norm_acr in seen_acronyms:
            existing = seen_acronyms[norm_acr]
            existing_sq = existing["source_quality"]
            if quality_order[sq] < quality_order[existing_sq]:
                # Current row is better — demote existing to log
                old_vk = existing["venue_key"]
                log(old_vk, "dedup_replaced", "source_quality", existing_sq, sq,
                    f"replaced by higher-quality row from {source}")
                seen_acronyms[norm_acr] = row
            else:
                vk = make_venue_key(acronym, full_name, seen_keys)
                row["venue_key"] = vk
                log(vk, "dedup_dropped", "venue_key", vk, "",
                    f"duplicate of {existing['venue_key']}; kept {existing['source']}")
            continue

        vk = make_venue_key(acronym, full_name, seen_keys)
        row["venue_key"] = vk
        # Update log entries that used __pending__
        for e in enrichment_log:
            if e["venue_key"] == "__pending__":
                e["venue_key"] = vk
        seen_acronyms[norm_acr] = row

    catalog_rows = list(seen_acronyms.values())

    # Verify no placeholder URLs in catalog
    for r in catalog_rows:
        if is_placeholder_url(r.get("website", "")):
            r["website"] = ""
            log(r["venue_key"], "clear_url", "website", r["website"], "", "safety pass")

    print(f"  catalog: {len(catalog_rows)} rows")
    print(f"  quarantine: {len(quarantine_rows)} rows")
    print(f"  enrichment_log: {len(enrichment_log)} entries")

    # Acceptance check
    missing_required = [
        r for r in catalog_rows
        if not r["type"] or not r["domain"] or not r["rank_tier"] or
           not r["source_quality"] or not r["venue_key"]
    ]
    iit_remaining = [r for r in catalog_rows if is_placeholder_url(r.get("website", ""))]
    print(f"  rows missing required fields: {len(missing_required)}")
    print(f"  rows with placeholder URLs remaining: {len(iit_remaining)}")

    # Write catalog.csv
    out_catalog = OUT_DIR / "catalog.csv"
    with out_catalog.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CATALOG_FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(catalog_rows, key=lambda r: (r["domain"], r["acronym"].upper())))
    print(f"  Wrote {out_catalog}")

    # Write quarantine.csv
    out_quar = OUT_DIR / "quarantine.csv"
    with out_quar.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=QUARANTINE_FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(quarantine_rows)
    print(f"  Wrote {out_quar}")

    # Write stub aliases.csv
    out_aliases = OUT_DIR / "aliases.csv"
    with out_aliases.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=ALIASES_FIELDS)
        w.writeheader()
    print(f"  Wrote {out_aliases} (stub — run build_venue_aliases.py)")

    # Write enrichment_log.csv
    out_log = OUT_DIR / "enrichment_log.csv"
    with out_log.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=ENRICHMENT_FIELDS)
        w.writeheader()
        w.writerows(enrichment_log)
    print(f"  Wrote {out_log}")

    # Write domains.csv
    out_domains = OUT_DIR / "domains.csv"
    seen_domain_pairs: set[tuple[str, str]] = set()
    domain_rows = []
    for d_slug, d_label, sf_slug, sf_label in DOMAINS_TAXONOMY:
        k = (d_slug, sf_slug)
        if k not in seen_domain_pairs:
            seen_domain_pairs.add(k)
            domain_rows.append({
                "domain_slug": d_slug,
                "domain_label": d_label,
                "subfield_slug": sf_slug,
                "subfield_label": sf_label,
            })
    with out_domains.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["domain_slug", "domain_label", "subfield_slug", "subfield_label"])
        w.writeheader()
        w.writerows(domain_rows)
    print(f"  Wrote {out_domains}")

    # Domain distribution
    domain_counts: dict[str, int] = {}
    cs_count = 0
    for r in catalog_rows:
        d = r["domain"]
        domain_counts[d] = domain_counts.get(d, 0) + 1
        if d == "computer_science":
            cs_count += 1
    total = len(catalog_rows)
    print(f"\nDomain distribution ({total} total):")
    for d, c in sorted(domain_counts.items(), key=lambda x: -x[1]):
        pct = 100 * c / total if total else 0
        print(f"  {c:4d} ({pct:4.1f}%)  {d}")
    print(f"\nCS share: {100*cs_count/total:.1f}% (target <=35%)")

    if missing_required:
        print(f"\nWARN: {len(missing_required)} rows missing required fields!")
    if iit_remaining:
        print(f"\nWARN: {len(iit_remaining)} placeholder URLs remaining!")
    else:
        print("\nPhase 1 PASSED: 0 placeholder URLs in catalog.")


if __name__ == "__main__":
    main()
