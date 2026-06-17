# Development & operations (not deployed)

This folder holds everything that is **not** required to build or run Rexive in production (Vercel + Railway). The deployable app lives at the repo root: `client/`, `server/`, `supabase/migrations/`, and `vercel.json`.

| Path | Purpose |
|------|---------|
| `scripts/` | Data ingestion, bootstrap, cron CLIs, verification |
| `data/` | Offline venue catalog CSVs and cleanup artifacts |
| `docs/` | Plans, runbooks, agent context, presentations |
| `backups/` | Pre-migration / prune JSON exports |
| `archive-Resxive/` | Legacy project snapshot (reference only) |
| `conferences_database*.csv` | Legacy conference source data |
| `FRESH_DATABASE_SETUP.md` | Supabase setup walkthrough |
| `plan.md` | Scratch planning notes |

## Common commands

Run from the **repo root**:

```bash
python _dev/scripts/bootstrap_all.py
python _dev/scripts/import-fellowships.py --csv path/to/fellowships.csv
python _dev/scripts/verify_production.py
python _dev/scripts/sync_catalog.py
python _dev/scripts/refresh-grants-gov.py
```

Scripts load env from `server/.env` at the repo root and read/write data under `_dev/`.
