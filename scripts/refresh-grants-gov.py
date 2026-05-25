#!/usr/bin/env python3
"""
refresh-grants-gov.py
Refresh fellowships sourced from grants.gov API.
Run via cron (e.g. weekly) or Railway cron job.

Grants.gov API: https://www.grants.gov/grantsws/rest/opportunities/search/
"""

import os
import time
import uuid
from datetime import datetime

import httpx
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
from supabase import create_client

load_dotenv()

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_SERVICE_KEY"]
GRANTS_API   = "https://www.grants.gov/grantsws/rest/opportunities/search/"

client = create_client(SUPABASE_URL, SUPABASE_KEY)
model  = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

FELLOWSHIP_KEYWORDS = [
    "fellowship", "graduate fellowship", "postdoctoral", "research award",
    "doctoral", "early career", "young investigator",
]


def search_grants(keyword: str, start: int = 0, rows: int = 100) -> list:
    payload = {
        "keyword":        keyword,
        "oppStatus":      "forecasted,posted",
        "startRecordNum": start,
        "rows":           rows,
    }
    try:
        resp = httpx.post(GRANTS_API, json=payload, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        return data.get("oppHits", [])
    except Exception as e:
        print(f"  API error for '{keyword}': {e}")
        return []


def grants_to_record(hit: dict) -> dict:
    opp_id = str(hit.get("id", uuid.uuid4()))
    name   = hit.get("title", "Unknown Grant")
    funder = hit.get("agencyName", "")
    close  = hit.get("closeDate", "")
    desc   = (hit.get("synopsis", "") or "")[:800]

    # Parse date
    deadline = None
    for fmt in ("%m/%d/%Y", "%Y-%m-%d"):
        try:
            deadline = datetime.strptime(close.strip(), fmt).strftime("%Y-%m-%d")
            break
        except (ValueError, AttributeError):
            pass

    text   = f"Grant: {name}. {funder}. {desc}"
    vector = model.encode(text, normalize_embeddings=True).tolist()

    return {
        "id":              f"grants_gov_{opp_id}",
        "name":            name,
        "category":        "Grant",
        "funder":          funder,
        "country":         "US",
        "description":     desc,
        "deadline":        deadline,
        "rolling_deadline": False,
        "data_source":     "grants_gov_api",
        "refresh_strategy": "grants_gov_api",
        "website":         f"https://www.grants.gov/web/grants/view-opportunity.html?oppId={opp_id}",
        "apply_url":       f"https://www.grants.gov/web/grants/view-opportunity.html?oppId={opp_id}",
        "embedding":       vector,
    }


def main():
    all_hits = []
    for kw in FELLOWSHIP_KEYWORDS:
        print(f"Searching: '{kw}'…")
        hits = search_grants(kw, rows=50)
        all_hits.extend(hits)
        time.sleep(0.5)

    # Deduplicate by id
    seen    = set()
    records = []
    for hit in all_hits:
        h_id = hit.get("id")
        if h_id and h_id not in seen:
            seen.add(h_id)
            records.append(grants_to_record(hit))

    print(f"\nUpserting {len(records)} unique grants…")
    batch_size = 20
    for i in range(0, len(records), batch_size):
        batch = records[i:i + batch_size]
        try:
            client.table("fellowships").upsert(batch, on_conflict="id").execute()
            print(f"  ✓ {i + len(batch)}/{len(records)}")
        except Exception as e:
            print(f"  ✗ Batch error: {e}")
        time.sleep(0.3)

    print("Done.")


if __name__ == "__main__":
    main()
