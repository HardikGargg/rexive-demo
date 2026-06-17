#!/usr/bin/env python3
"""
verify_production.py — Post-bootstrap production readiness checks.

Runs SQL-equivalent counts via Supabase REST and exits non-zero on failures.

Usage:
  python _dev/scripts/verify_production.py
  python _dev/scripts/verify_production.py --json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from _paths import REPO_ROOT, DEV_ROOT
ROOT = DEV_ROOT
load_dotenv(REPO_ROOT / "server" / ".env")
load_dotenv(ROOT / ".env", override=False)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_SERVICE_KEY")
    if not url or not key:
        print("ERROR: SUPABASE_URL / SUPABASE_SERVICE_KEY missing")
        sys.exit(1)

    from supabase import create_client

    c = create_client(url, key)

    def count(table: str, **filters) -> int:
        q = c.table(table).select("id", count="exact")
        for col, val in filters.items():
            if val is None:
                q = q.is_(col, "null")
            else:
                q = q.eq(col, val)
        return q.limit(0).execute().count or 0

    venues = count("venues")
    fellowships = count("fellowships")
    verified = count("venues", identity_status="verified")
    events = count("venue_events")
    typical_month = count("venues")  # placeholder, replaced below
    typical_month = (
        c.table("venues")
        .select("id", count="exact")
        .not_.is_("deadline_typical_month", "null")
        .limit(0)
        .execute()
        .count
        or 0
    )

    # Non-CS/ECE domains should be absent
    bad_domains = []
    for domain in (
        "medicine", "life_sciences", "physical_sciences", "business_economics",
        "management_logistics", "social_sciences", "humanities_arts", "law",
        "environmental_earth", "agriculture_food", "education", "multidisciplinary",
    ):
        n = count("venues", domain=domain)
        if n:
            bad_domains.append({"domain": domain, "count": n})

    checks = {
        "venues": {"value": venues, "min": 300, "max": 400},
        "fellowships": {"value": fellowships, "min": 100, "max": 250},
        "verified_venues": {"value": verified, "min": 100},
        "venue_events": {"value": events, "min": 50},
        "deadline_typical_month_set": {"value": typical_month, "min": 0},
        "non_cs_domains": {"value": bad_domains, "expect_empty": True},
    }

    failures: list[str] = []
    if not (checks["venues"]["min"] <= venues <= checks["venues"]["max"]):
        failures.append(f"venues={venues} outside [{checks['venues']['min']}, {checks['venues']['max']}]")
    if not (checks["fellowships"]["min"] <= fellowships <= checks["fellowships"]["max"]):
        failures.append(f"fellowships={fellowships} outside expected range")
    if verified < checks["verified_venues"]["min"]:
        failures.append(f"verified_venues={verified} < {checks['verified_venues']['min']}")
    if events < checks["venue_events"]["min"]:
        failures.append(f"venue_events={events} < {checks['venue_events']['min']}")
    if bad_domains:
        failures.append(f"non_cs_domains present: {bad_domains}")

    # Schema: migration 015
    try:
        c.table("venues").select("deadline_typical_month").limit(1).execute()
    except Exception as exc:
        failures.append(f"deadline_typical_month column missing: {exc}")

    result = {
        "ok": len(failures) == 0,
        "counts": {
            "venues": venues,
            "fellowships": fellowships,
            "verified_venues": verified,
            "venue_events": events,
            "deadline_typical_month_set": typical_month,
        },
        "failures": failures,
    }

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("Production verification")
        print("-" * 40)
        for k, v in result["counts"].items():
            print(f"  {k}: {v}")
        if failures:
            print("\nFAILURES:")
            for f in failures:
                print(f"  - {f}")
        else:
            print("\nAll checks passed.")

    sys.exit(0 if result["ok"] else 1)


if __name__ == "__main__":
    main()
