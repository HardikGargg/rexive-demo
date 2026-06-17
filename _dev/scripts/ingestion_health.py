#!/usr/bin/env python3
"""
ingestion_health.py - Step 7 operator dashboard / alerting CLI.
See docs/venue-ingestion-pipeline-plan.md (Rollout step 7).

Prints a human-readable ingestion dashboard built from sync_runs and the
quarantine/anchor backlogs, then exits non-zero when there are alerts so it can
double as a cron health check:

  python _dev/scripts/ingestion_health.py            # dashboard, exit 1 if any error alert
  python _dev/scripts/ingestion_health.py --json     # raw JSON (for piping)
  python _dev/scripts/ingestion_health.py --warn-exit # also exit non-zero on warnings

Shares its logic with the /cron/ingestion-health endpoint via
server/ingestion_health.compute_health.

Requires: pip install supabase python-dotenv
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from supabase import create_client

from _paths import REPO_ROOT, DEV_ROOT
ROOT = DEV_ROOT
sys.path.insert(0, str(REPO_ROOT / "server"))
load_dotenv(REPO_ROOT / "server" / ".env")
load_dotenv(ROOT / ".env", override=False)

from ingestion_health import compute_health  # noqa: E402  (after sys.path setup)

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_SERVICE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    print("ERROR: SUPABASE_URL / SUPABASE_SERVICE_KEY missing from server/.env")
    sys.exit(2)

LEVEL_TAG = {"error": "[ERROR]", "warn": "[WARN ]", "info": "[INFO ]"}


def render(h: dict) -> None:
    print("=" * 68)
    print(f" Ingestion health  -  generated {h['generated_at']}  (window {h['lookback_days']}d)")
    print(f" status: {'OK' if h['ok'] else 'NEEDS ATTENTION'}")
    print("=" * 68)

    print("\nPipelines")
    for name, p in h["pipelines"].items():
        latest = p["latest"]
        if latest:
            print(f"  {name:9s} last={latest['status']:7s} "
                  f"applied={latest['applied']:<4} quar={latest['quarantined']:<4} "
                  f"rej={latest['rejected']:<4} "
                  f"last_success={p['last_success_age_days']}d ago  runs={p['runs_in_window']}")
        else:
            print(f"  {name:9s} (no runs in window)")

    if h["sources"]:
        print("\nSources (window totals)")
        for src, a in sorted(h["sources"].items()):
            print(f"  {src:18s} scanned={a['scanned']:<5} applied={a['applied']:<5} "
                  f"quar={a['quarantined']:<5} rej={a['rejected']:<5} runs={a['runs']}")

    q = h["quarantine"]
    print(f"\nQuarantine backlog: {q['pending_total']} pending"
          + (f", oldest {q['oldest_pending_age_days']}d" if q['oldest_pending_age_days'] is not None else ""))
    for reason, n in sorted(q["by_reason"].items(), key=lambda kv: -kv[1]):
        print(f"    {n:>4}  {reason}")
    print(f"Anchor proposals awaiting review: {h['anchors']['awaiting_review']}")

    print("\nAlerts")
    if not h["alerts"]:
        print("  (none)")
    else:
        for a in h["alerts"]:
            print(f"  {LEVEL_TAG.get(a['level'], '[?????]')} {a['code']}: {a['message']}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--json", action="store_true", help="Emit raw JSON instead of a dashboard")
    parser.add_argument("--warn-exit", action="store_true",
                        help="Exit non-zero on warnings too (default: only on errors)")
    parser.add_argument("--lookback-days", type=int, default=14)
    args = parser.parse_args()

    client = create_client(SUPABASE_URL, SUPABASE_KEY)
    health = compute_health(client, lookback_days=args.lookback_days)

    if args.json:
        print(json.dumps(health, indent=2))
    else:
        render(health)

    has_error = any(a["level"] == "error" for a in health["alerts"])
    has_warn = any(a["level"] == "warn" for a in health["alerts"])
    if has_error or (args.warn_exit and has_warn):
        sys.exit(1)


if __name__ == "__main__":
    main()
