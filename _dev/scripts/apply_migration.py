#!/usr/bin/env python3
"""
apply_migration.py  –  Apply a Supabase migration using the database's
pg_net extension or direct psycopg2 connection.

Usage:
  python _dev/scripts/apply_migration.py supabase/migrations/015_venue_bootstrap.sql

Requires the DB connection string (SUPABASE_DB_URL) in server/.env:
  SUPABASE_DB_URL=postgresql://postgres:[password]@db.[project].supabase.co:5432/postgres

If SUPABASE_DB_URL is not set, the script prints the SQL for manual execution
in the Supabase SQL Editor (https://supabase.com/dashboard → SQL Editor).
"""

from __future__ import annotations
import os
import sys
from pathlib import Path

from _paths import REPO_ROOT, DEV_ROOT
ROOT = DEV_ROOT

from dotenv import load_dotenv
load_dotenv(REPO_ROOT / "server" / ".env")
load_dotenv(ROOT / ".env", override=False)


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python _dev/scripts/apply_migration.py <path/to/migration.sql>")
        sys.exit(1)

    sql_path = Path(sys.argv[1])
    if not sql_path.exists():
        sql_path = REPO_ROOT / sys.argv[1]
    if not sql_path.exists():
        print(f"ERROR: {sys.argv[1]} not found")
        sys.exit(1)

    sql = sql_path.read_text(encoding="utf-8")

    db_url = os.environ.get("SUPABASE_DB_URL") or os.environ.get("DATABASE_URL")

    if not db_url:
        print("=" * 70)
        print(f"  SUPABASE_DB_URL not set in server/.env")
        print("=" * 70)
        print()
        print("  To apply this migration, paste the following SQL into:")
        print("  https://supabase.com/dashboard → your project → SQL Editor")
        print()
        print("-" * 70)
        print(sql)
        print("-" * 70)
        return

    try:
        import psycopg2
    except ImportError:
        print("psycopg2 not installed. Run: pip install psycopg2-binary")
        print()
        print("Paste this SQL in your Supabase SQL Editor instead:")
        print("-" * 70)
        print(sql)
        return

    print(f"Connecting to DB …")
    conn = psycopg2.connect(db_url)
    conn.autocommit = True
    cur = conn.cursor()
    try:
        cur.execute(sql)
        print(f"Migration applied: {sql_path.name}")
    except Exception as exc:
        print(f"ERROR: {exc}")
        sys.exit(1)
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    main()
