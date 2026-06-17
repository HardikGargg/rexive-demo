# Rexive

**Research discovery platform** — personalized fellowships, grants, venues, and conferences for **CS/ECE** researchers.

## Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Vite + React 19 + TypeScript + Tailwind CSS |
| Auth | Firebase Auth (Google Sign-In) |
| API | FastAPI (Python 3.11) |
| Database | Supabase (PostgreSQL + pgvector) |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` (384-dim) |
| Deploy | Vercel (frontend) + Railway (API) |

---

## Quick Start

> **Use a fresh Supabase project** — do not reuse the ResNet database.  
> Full step-by-step: [`_dev/FRESH_DATABASE_SETUP.md`](_dev/FRESH_DATABASE_SETUP.md)  
> Production rollout: [`_dev/docs/backend-production-readiness-plan.md`](_dev/docs/backend-production-readiness-plan.md)

### 1. Supabase — migrations

Run each file in `supabase/migrations/` **in order** (001 through 015). See the full table in [`_dev/FRESH_DATABASE_SETUP.md`](_dev/FRESH_DATABASE_SETUP.md).

### 2. Firebase

1. Create a Firebase project at [console.firebase.google.com](https://console.firebase.google.com)
2. Enable **Google** sign-in
3. Download Admin SDK JSON → `server/firebase-admin.json`

### 3. Server

```bash
cd server
cp .env.example .env   # fill all vars — see Environment Variables below
pip install -r requirements.txt
python main.py
```

### 4. Client

```bash
cd client
cp .env.example .env
npm install
npm run dev
```

### 5. Bootstrap data (venues + fellowships)

```bash
# One-shot venue pipeline (~353 CS/ECE venues)
python _dev/scripts/bootstrap_all.py

# Fellowships (CS/ECE only; ~162 rows after prune)
python _dev/scripts/import-fellowships.py --csv fellowships.csv

# Verify
python _dev/scripts/verify_production.py
python _dev/scripts/ingestion_health.py
```

---

## Deployment

### Frontend → Vercel

Set all `VITE_*` env vars in the Vercel dashboard. `vercel.json` builds `client/`.

### API → Railway

`server/Dockerfile` pre-downloads the embedding model at build. Set all server env vars (see below).

### Production crons

All require header `X-Cron-Secret: <CRON_SECRET>`:

| Schedule (UTC) | Endpoint |
|----------------|----------|
| 06:00 daily | `POST /api/v1/cron/refresh-venue-deadlines` |
| 06:30 daily | `POST /api/v1/cron/ingestion-health` |
| 09:00 daily | `POST /api/v1/cron/deadline-reminders` |

Weekly (CLI): `python _dev/scripts/sync_catalog.py`, `python _dev/scripts/refresh-grants-gov.py`

Operational runbook: [`_dev/docs/venue-ingestion-rollout-runbook.md`](_dev/docs/venue-ingestion-rollout-runbook.md)

---

## Project Structure

```
rexive/
├── client/                 # Vite React frontend (Vercel)
├── server/                 # FastAPI API (Railway)
├── supabase/migrations/    # SQL 001–015
├── vercel.json
└── _dev/                   # Not deployed — scripts, data, docs, backups
    ├── scripts/            # bootstrap, import, cron CLIs
    ├── data/venues/        # offline catalog CSVs
    └── docs/               # plans and runbooks
```

See [`_dev/README.md`](_dev/README.md) for the full non-deploy layout.

---

## Environment Variables

### Client (`client/.env`)

```
VITE_API_URL=https://api.rexive.app
VITE_FIREBASE_API_KEY=
VITE_FIREBASE_AUTH_DOMAIN=
VITE_FIREBASE_PROJECT_ID=
VITE_FIREBASE_STORAGE_BUCKET=
VITE_FIREBASE_MESSAGING_SENDER_ID=
VITE_FIREBASE_APP_ID=
VITE_SUPABASE_URL=
VITE_SUPABASE_ANON_KEY=
```

### Server (`server/.env`)

See [`server/.env.example`](server/.env.example) for the full list. Required for production:

```
SUPABASE_URL=
SUPABASE_SERVICE_KEY=
FIREBASE_PROJECT_ID=
GOOGLE_APPLICATION_CREDENTIALS=firebase-admin.json
CRON_SECRET=
CORS_ORIGINS=https://rexive.app,https://www.rexive.app
ADMIN_EMAILS=you@domain.com          # required in prod (admin API)
GITHUB_TOKEN=                          # CCF-Deadlines API
OPENALEX_MAILTO=you@domain.com
REXIVE_REQUIRE_VERIFIED=true
```

---

## Key docs

| Doc | Purpose |
|-----|---------|
| [`_dev/docs/backend-production-readiness-plan.md`](_dev/docs/backend-production-readiness-plan.md) | Master production checklist |
| [`_dev/docs/venue-ingestion-pipeline-plan.md`](_dev/docs/venue-ingestion-pipeline-plan.md) | Trust architecture |
| [`_dev/docs/venue-ingestion-rollout-runbook.md`](_dev/docs/venue-ingestion-rollout-runbook.md) | Operator runbook |
| [`_dev/docs/database-cleanup-cs-ece-plan.md`](_dev/docs/database-cleanup-cs-ece-plan.md) | CS/ECE scope rules |
