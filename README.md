# Rexive

**Research discovery platform** — personalized fellowships, grants, venues, and conferences based on your research profile.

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
> Full step-by-step: [`supabase/FRESH_DATABASE_SETUP.md`](supabase/FRESH_DATABASE_SETUP.md)

### 1. Supabase — new project + migrations

1. Create a **new** project at [supabase.com/dashboard](https://supabase.com/dashboard)
2. In the SQL editor, run each file in `supabase/migrations/` **in order**:

| Order | File |
|-------|------|
| 1 | `001_core_users_profile.sql` |
| 2 | `002_venues_base.sql` |
| 3 | `003_venues_v2_schema.sql` |
| 4 | `004_venues_v2_seed.sql` |
| 5 | `005_fellowships.sql` |
| 6 | `006_vector_rpcs.sql` |
| 7 | `007_notifications_reminders.sql` |

After importing fellowships (step 5 below), also run `008_post_import_indexes.sql`.

### 2. Firebase — setup

1. Create a Firebase project at [console.firebase.google.com](https://console.firebase.google.com)
2. Enable **Google** sign-in under Authentication → Sign-in method
3. Add `localhost` and your production domain to authorized domains
4. Download the Admin SDK JSON key (`Project Settings → Service Accounts → Generate new private key`)
5. Save as `server/firebase-admin.json`

### 3. Server

```bash
cd server
cp .env.example .env
# Fill in SUPABASE_URL, SUPABASE_SERVICE_KEY, FIREBASE_PROJECT_ID, CRON_SECRET
pip install -r requirements.txt
python main.py
```

### 4. Client

```bash
cd client
cp .env.example .env
# Fill in all VITE_* variables from Firebase console + Supabase dashboard
npm install
npm run dev
```

### 5. Import fellowships + venue embeddings

```bash
cd scripts
# Copy fellowships.csv from the ResNet project (or your enriched export)
python import-fellowships.py --csv "H:/SEM4/DBMS/project/fellowships.csv"
python backfill-venue-embeddings.py
```

Then run `008_post_import_indexes.sql` in the Supabase SQL editor.

---

## Deployment

### Frontend → Vercel

```bash
vercel deploy
# Set all VITE_* env vars in Vercel dashboard
```

### API → Railway

```bash
# Push to Railway, set env vars in Railway dashboard
# Dockerfile is in server/Dockerfile
```

### Deadline reminder cron

Set up a Railway cron or Supabase Edge Function to call:

```
POST https://api.rexive.app/api/v1/cron/deadline-reminders
X-Cron-Secret: <your CRON_SECRET>
```

Run daily at 09:00 UTC.

---

## Project Structure

```
rexive/
├── client/                    # Vite React frontend
│   ├── App.tsx                # Router + auth gate
│   ├── firebase.ts            # Firebase init
│   ├── components/
│   │   ├── auth/              Login, OnboardingWizard
│   │   ├── home/              ForYouHome (personalized)
│   │   ├── venues/            VenuesBrowse, VenueDashboard, ArchiveSection
│   │   ├── fellowships/       FellowshipsBrowse, FellowshipDetail
│   │   ├── profile/           ProfileView, SettingsView
│   │   ├── layout/            Sidebar, Header
│   │   └── shared/            Spinner
│   └── services/
│       ├── api.ts             Base fetch + Firebase token injection
│       ├── venueService.ts
│       ├── fellowshipService.ts
│       ├── discoverService.ts
│       └── notificationService.ts
├── server/                    # FastAPI backend
│   ├── main.py                Auth sync + app setup
│   ├── auth.py                Firebase Admin JWT middleware
│   ├── venues.py              Venues CRUD + follow
│   ├── fellowships.py         Fellowships CRUD + follow
│   ├── discover.py            Personalized vector homepage
│   ├── profile.py             Profile CRUD + embedding
│   ├── notifications.py       Notifications + cron
│   ├── embeddings.py          SentenceTransformer wrapper
│   └── Dockerfile
├── supabase/migrations/       SQL migrations (apply in order)
└── scripts/
    ├── import-fellowships.py  CSV → Supabase + embeddings
    └── refresh-grants-gov.py  Grants.gov API refresh cron
```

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

```
SUPABASE_URL=
SUPABASE_SERVICE_KEY=
FIREBASE_PROJECT_ID=
GOOGLE_APPLICATION_CREDENTIALS=firebase-admin.json
CRON_SECRET=
CORS_ORIGINS=https://rexive.app,http://localhost:5173
```
