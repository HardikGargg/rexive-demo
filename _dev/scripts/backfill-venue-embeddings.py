#!/usr/bin/env python3
"""
backfill-venue-embeddings.py
Generate and store 384-dim embeddings for all venues in a fresh Rexive database.

Usage:
  python backfill-venue-embeddings.py
"""

import os
import sys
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
model  = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")


def venue_text(v: dict) -> str:
    return f"{v.get('acronym', '')}. {v.get('full_name', '')}. {v.get('field', '')}"


def main():
    res = client.table("venues").select("id, acronym, full_name, field").execute()
    venues = res.data or []
    if not venues:
        print("No venues found. Run venue seed migrations first.")
        sys.exit(1)

    print(f"Embedding {len(venues)} venues…")
    updated = 0
    for v in venues:
        text   = venue_text(v)
        vector = model.encode(text, normalize_embeddings=True).tolist()
        client.table("venues").update({"embedding": vector}).eq("id", v["id"]).execute()
        updated += 1
        if updated % 20 == 0:
            print(f"  {updated}/{len(venues)}")

    print(f"Done. Updated {updated} venue embeddings.")


if __name__ == "__main__":
    main()
