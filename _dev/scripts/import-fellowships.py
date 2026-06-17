#!/usr/bin/env python3
"""
import-fellowships.py
Import fellowships.csv into Supabase with embeddings.

Usage:
  pip install supabase sentence-transformers python-dotenv
  python import-fellowships.py --csv path/to/fellowships.csv
"""

import argparse
import csv
import os
import sys
import time
import uuid
from datetime import datetime
from pathlib import Path

from _paths import REPO_ROOT
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
from supabase import create_client

load_dotenv()
load_dotenv(REPO_ROOT / "server" / ".env")

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_SERVICE_KEY"]

client = create_client(SUPABASE_URL, SUPABASE_KEY)

print("Loading embedding model…")
model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
print("Model loaded.")


def embed(text: str) -> list:
    return model.encode(text, normalize_embeddings=True).tolist()


def fellowship_text(row: dict) -> str:
    name        = row.get("name", "")
    category    = row.get("category", "")
    domain      = row.get("domain", "")
    funder      = row.get("funder", "")
    description = (row.get("description", "") or "")[:500]
    return f"{name}. {category}. {domain}. {funder}. {description}"


def parse_date(raw: str) -> str | None:
    if not raw or raw.lower() in ("", "none", "null", "unknown"):
        return None
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%B %d, %Y", "%b %d, %Y"):
        try:
            return datetime.strptime(raw.strip(), fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass
    return None


def bool_field(raw: str) -> bool:
    return str(raw).strip().lower() in ("true", "yes", "1")


def import_csv(csv_path: str, batch_size: int = 50, dry_run: bool = False, skip_embed: bool = False):
    path  = Path(csv_path)
    if not path.exists():
        print(f"ERROR: file not found: {csv_path}", file=sys.stderr)
        sys.exit(1)

    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = list(csv.DictReader(f))

    total = len(reader)
    print(f"Importing {total} rows from {path.name}")

    batch     = []
    processed = 0
    errors    = 0

    for i, row in enumerate(reader, 1):
        row_id = row.get("id") or str(uuid.uuid4())

        deadline = parse_date(row.get("application_close_date") or row.get("deadline") or "")

        text    = fellowship_text(row)
        vector  = None if skip_embed else embed(text)

        record = {
            "id":                       row_id,
            "name":                     row.get("name", "").strip() or None,
            "category":                 row.get("category", "").strip() or None,
            "ecosystem":                row.get("ecosystem", "").strip() or None,
            "domain":                   row.get("domain", "").strip() or None,
            "eligibility_type":         row.get("eligibility_type", "").strip() or None,
            "funder":                   row.get("funder", "").strip() or None,
            "country":                  row.get("country", "").strip() or None,
            "amount":                   row.get("amount", "").strip() or None,
            "application_open_date":    row.get("application_open_date", "").strip() or None,
            "application_close_date":   row.get("application_close_date", "").strip() or None,
            "application_window_notes": row.get("application_window_notes", "").strip() or None,
            "deadline":                 deadline,
            "rolling_deadline":         bool_field(row.get("rolling_deadline", "")),
            "featured":                 bool_field(row.get("featured", "")),
            "india_eligible":           row.get("india_eligible", "").strip() or None,
            "description":              (row.get("description", "") or "").strip() or None,
            "website":                  row.get("website", "").strip() or None,
            "apply_url":                row.get("apply_url", "").strip() or None,
            "application_type":         row.get("application_type", "").strip() or None,
            "data_source":              row.get("data_source", "").strip() or None,
            "date_confidence":          row.get("date_confidence", "").strip() or None,
            "refresh_strategy":         row.get("refresh_strategy", "").strip() or None,
            "embedding":                vector,
        }

        batch.append(record)
        processed += 1

        if len(batch) >= batch_size or i == total:
            if dry_run:
                print(f"[DRY RUN] Would upsert batch of {len(batch)} (row {i}/{total})")
            else:
                try:
                    client.table("fellowships").upsert(batch, on_conflict="id").execute()
                    print(f"  ✓ Upserted rows {i - len(batch) + 1}–{i} / {total}")
                except Exception as e:
                    print(f"  ✗ Batch error: {e}", file=sys.stderr)
                    errors += len(batch)
                time.sleep(0.2)  # Rate limit guard
            batch = []

    print(f"\nDone. {processed} rows processed, {errors} errors.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv",        required=True, help="Path to fellowships.csv")
    parser.add_argument("--batch",      type=int, default=50,    help="Upsert batch size")
    parser.add_argument("--dry-run",    action="store_true",     help="Preview without writing")
    parser.add_argument("--skip-embed", action="store_true",     help="Skip embedding (faster test run)")
    args = parser.parse_args()

    import_csv(args.csv, batch_size=args.batch, dry_run=args.dry_run, skip_embed=args.skip_embed)


if __name__ == "__main__":
    main()
