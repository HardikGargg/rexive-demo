#!/usr/bin/env python3
"""
import_venue_catalog.py
One-shot import of data/venues/catalog.csv + aliases.csv into Supabase.

Mapping (per docs/venue-catalog-overhaul.md):
  catalog.csv → venues
    venue_key        → venue_key  (UNIQUE; conflict key)
    acronym          → acronym
    full_name        → full_name
    type             → type
    rank_tier        → core_rank
    rank_source      → rank_source
    website          → website
    issn             → issn
    dblp_key         → dblp_key
    openalex_id      → openalex_id
    domain           → domain (also linked via venue_research_area)
    subfield         → subfield, field (display fallback)
    country_scope    → country_scope
    submission_model → submission_model + accepts_submissions_year_round (rolling/year_round)
    source           → source
    source_quality   → source_quality
    notes            → notes
  aliases.csv → venue_aliases (resolved by venue_key → venues.id)

Embeddings: regenerated for new/updated rows using sentence-transformers/all-MiniLM-L6-v2.

Usage:
  python scripts/import_venue_catalog.py [--dry-run] [--no-embeddings] [--limit N]

Requires: pip install supabase python-dotenv sentence-transformers
"""

from __future__ import annotations

import argparse
import csv
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from dotenv import load_dotenv
from supabase import create_client

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / "server" / ".env")
load_dotenv(ROOT / ".env", override=False)

CATALOG_PATH = ROOT / "data" / "venues" / "catalog.csv"
ALIASES_PATH = ROOT / "data" / "venues" / "aliases.csv"

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_SERVICE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    print("ERROR: SUPABASE_URL / SUPABASE_SERVICE_KEY missing from server/.env")
    sys.exit(1)

client = create_client(SUPABASE_URL, SUPABASE_KEY)

ROLLING_MODELS = {"rolling", "year_round", "yearround", "continuous"}


def norm_acronym(s: str) -> str:
    return re.sub(r"\s+", "", (s or "").strip().lower())


def coerce_rank(tier: str | None) -> str | None:
    if not tier:
        return None
    tier = tier.strip()
    if tier in {"A+", "A*"}:
        return "A*"
    if tier in {"A", "B", "C"}:
        return tier
    if tier.upper() in {"N/A", "UNRANKED", ""}:
        return None
    return tier


def parse_catalog() -> list[dict]:
    if not CATALOG_PATH.exists():
        print(f"ERROR: {CATALOG_PATH} not found")
        sys.exit(1)
    with CATALOG_PATH.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def parse_aliases() -> list[dict]:
    if not ALIASES_PATH.exists():
        return []
    with ALIASES_PATH.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def row_to_venue_payload(row: dict) -> dict:
    submission_model = (row.get("submission_model") or "").strip().lower()
    rolling = submission_model in ROLLING_MODELS
    venue_type = (row.get("type") or "").strip().lower()
    if venue_type not in {"conference", "journal"}:
        venue_type = "conference"

    field_display = row.get("subfield") or row.get("domain") or row.get("legacy_category") or ""

    return {
        "venue_key":        row["venue_key"].strip(),
        "type":             venue_type,
        "acronym":          (row.get("acronym") or "").strip(),
        "full_name":        (row.get("full_name") or "").strip(),
        "core_rank":        coerce_rank(row.get("rank_tier")),
        "rank_source":      (row.get("rank_source") or "").strip() or None,
        "field":            field_display.strip() or None,
        "website":          (row.get("website") or "").strip() or None,
        "issn":             (row.get("issn") or "").strip() or None,
        "dblp_key":         (row.get("dblp_key") or "").strip() or None,
        "openalex_id":      (row.get("openalex_id") or "").strip() or None,
        "domain":           (row.get("domain") or "").strip() or None,
        "subfield":         (row.get("subfield") or "").strip() or None,
        "country_scope":    (row.get("country_scope") or "").strip() or None,
        "submission_model": submission_model or None,
        "accepts_submissions_year_round": rolling,
        "source":           (row.get("source") or "").strip() or None,
        "source_quality":   (row.get("source_quality") or "").strip() or None,
        "notes":            (row.get("notes") or "").strip() or None,
        "catalog_imported_at": datetime.now(timezone.utc).isoformat(),
    }


def chunked(seq: list, size: int) -> Iterable[list]:
    for i in range(0, len(seq), size):
        yield seq[i:i + size]


def upsert_venues(rows: list[dict], dry_run: bool) -> dict[str, str]:
    """Upsert venue rows; return {venue_key: venue_id}."""
    print(f"Upserting {len(rows)} venues (chunks of 100)…")
    if dry_run:
        for r in rows[:3]:
            print(f"  DRY: {r['venue_key']} → {r['acronym']} ({r['type']}, {r['domain']})")
        return {}

    venue_key_to_id: dict[str, str] = {}
    inserted = 0
    for chunk in chunked(rows, 100):
        try:
            res = client.table("venues").upsert(chunk, on_conflict="venue_key").execute()
            for v in (res.data or []):
                if v.get("venue_key"):
                    venue_key_to_id[v["venue_key"]] = v["id"]
            inserted += len(res.data or [])
            print(f"  +{len(res.data or [])} (running total {inserted})")
        except Exception as exc:
            print(f"  WARN chunk failed: {exc}; falling back to per-row")
            for r in chunk:
                try:
                    res = client.table("venues").upsert(r, on_conflict="venue_key").execute()
                    if res.data:
                        venue_key_to_id[r["venue_key"]] = res.data[0]["id"]
                        inserted += 1
                except Exception as e2:
                    # Legacy rows seeded in migration 004 share an acronym but lack
                    # venue_key, so the INSERT side of upsert collides on
                    # idx_venues_acronym. Fall back to UPDATE-by-acronym.
                    err_str = str(e2)
                    is_acronym_conflict = (
                        "idx_venues_acronym" in err_str
                        or ("23505" in err_str and "acronym" in err_str.lower())
                    )
                    if is_acronym_conflict:
                        try:
                            patch = {k: v for k, v in r.items() if v is not None}
                            res2 = (
                                client.table("venues")
                                .update(patch)
                                .eq("acronym", r["acronym"])
                                .execute()
                            )
                            if res2.data:
                                venue_key_to_id[r["venue_key"]] = res2.data[0]["id"]
                                inserted += 1
                                continue
                        except Exception as e3:
                            print(f"    SKIP {r['venue_key']}: acronym-update fallback also failed: {e3}")
                            continue
                    print(f"    SKIP {r['venue_key']}: {e2}")

    # Fill any gaps (rows that existed already and weren't returned)
    missing = [r["venue_key"] for r in rows if r["venue_key"] not in venue_key_to_id]
    for chunk in chunked(missing, 200):
        res = client.table("venues").select("id, venue_key").in_("venue_key", chunk).execute()
        for v in (res.data or []):
            venue_key_to_id[v["venue_key"]] = v["id"]

    print(f"Resolved {len(venue_key_to_id)} venue ids.")
    return venue_key_to_id


def link_research_areas(rows: list[dict], venue_key_to_id: dict[str, str], dry_run: bool):
    """Link each venue to its top-level domain research_area (by domain slug)."""
    res = client.table("research_area").select("id, slug").execute()
    slug_to_id = {r["slug"]: r["id"] for r in (res.data or [])}

    pairs: list[dict] = []
    for r in rows:
        domain = (r.get("domain") or "").strip()
        venue_id = venue_key_to_id.get(r["venue_key"])
        area_id = slug_to_id.get(domain)
        if venue_id and area_id:
            pairs.append({"venue_id": venue_id, "area_id": area_id})

    print(f"Linking {len(pairs)} venue↔research_area pairs…")
    if dry_run:
        return

    for chunk in chunked(pairs, 500):
        try:
            client.table("venue_research_area").upsert(chunk, on_conflict="venue_id,area_id").execute()
        except Exception as exc:
            print(f"  WARN VRA chunk: {exc}")


def import_aliases(aliases: list[dict], venue_key_to_id: dict[str, str], dry_run: bool):
    payload = []
    for a in aliases:
        vid = venue_key_to_id.get((a.get("venue_key") or "").strip())
        if not vid:
            continue
        alias = (a.get("alias") or "").strip()
        norm = (a.get("normalized_alias") or norm_acronym(alias))
        if not alias or not norm:
            continue
        payload.append({"venue_id": vid, "alias": alias, "normalized_alias": norm})

    print(f"Inserting {len(payload)} venue_aliases…")
    if dry_run:
        return

    for chunk in chunked(payload, 500):
        try:
            client.table("venue_aliases").upsert(chunk, on_conflict="venue_id,normalized_alias").execute()
        except Exception as exc:
            print(f"  WARN aliases chunk: {exc}")


def regenerate_embeddings(rows: list[dict], venue_key_to_id: dict[str, str], dry_run: bool):
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError:
        print("WARN: sentence-transformers not installed; skipping embeddings")
        return

    print("Loading embedding model…")
    model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

    texts: list[str] = []
    venue_ids: list[str] = []
    for r in rows:
        vid = venue_key_to_id.get(r["venue_key"])
        if not vid:
            continue
        text = f"{r.get('acronym','')}. {r.get('full_name','')}. {r.get('field') or ''}".strip()
        texts.append(text)
        venue_ids.append(vid)

    print(f"Embedding {len(texts)} venues (batches of 64)…")
    if dry_run:
        return

    BATCH = 64
    done = 0
    for i in range(0, len(texts), BATCH):
        batch_texts = texts[i:i + BATCH]
        batch_ids = venue_ids[i:i + BATCH]
        vecs = model.encode(batch_texts, normalize_embeddings=True, show_progress_bar=False)
        for vid, vec in zip(batch_ids, vecs):
            try:
                client.table("venues").update({"embedding": vec.tolist()}).eq("id", vid).execute()
            except Exception as exc:
                print(f"  WARN embed {vid}: {exc}")
        done += len(batch_texts)
        print(f"  {done}/{len(texts)}")
        time.sleep(0.05)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-embeddings", action="store_true")
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args()

    rows_raw = parse_catalog()
    if args.limit:
        rows_raw = rows_raw[: args.limit]
        print(f"--limit applied: importing first {len(rows_raw)} rows")

    payloads = [row_to_venue_payload(r) for r in rows_raw if r.get("venue_key")]

    print(f"Catalog rows: {len(payloads)}")
    venue_key_to_id = upsert_venues(payloads, args.dry_run)

    if not args.dry_run and not venue_key_to_id:
        print("ERROR: no venue ids resolved; aborting downstream steps")
        sys.exit(2)

    link_research_areas(payloads, venue_key_to_id, args.dry_run)

    aliases = parse_aliases()
    print(f"Alias rows: {len(aliases)}")
    import_aliases(aliases, venue_key_to_id, args.dry_run)

    if not args.no_embeddings:
        regenerate_embeddings(payloads, venue_key_to_id, args.dry_run)

    print("Done.")


if __name__ == "__main__":
    main()
