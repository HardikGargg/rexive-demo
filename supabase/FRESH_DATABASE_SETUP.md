# Fresh Supabase Database Setup for Rexive

Rexive uses a **separate Supabase project** from ResNet. Do not point Rexive at your existing ResNet database.

---

## 1. Create a new Supabase project

1. Go to [supabase.com/dashboard](https://supabase.com/dashboard) → **New project**
2. Choose a name (e.g. `rexive-prod` or `rexive-dev`)
3. Set a strong database password and region
4. Wait for the project to finish provisioning

---

## 2. Enable pgvector

In the Supabase SQL editor, run:

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

(Migration `001` also enables this, but running it first avoids errors.)

---

## 3. Apply migrations in order

Open **SQL Editor** and run each file from `supabase/migrations/` **in this exact order**:

| # | File | Purpose |
|---|------|---------|
| 1 | `001_core_users_profile.sql` | Users (firebase_uid), profile, notifications |
| 2 | `002_venues_base.sql` | Venues, events, follows, minimal paper tables |
| 3 | `003_venues_v2_schema.sql` | Research areas, RPCs, venue embeddings column |
| 4 | `004_venues_v2_seed.sql` | ~75 CS venues + research area links |
| 5 | `005_fellowships.sql` | Fellowships table + follow table |
| 6 | `006_vector_rpcs.sql` | match_fellowships, match_venues, match_discovery |
| 7 | `007_notifications_reminders.sql` | Deadline reminder jobs + triggers |

---

## 4. Copy credentials into Rexive

From **Project Settings → API**:

**Server** (`server/.env`):
```
SUPABASE_URL=https://YOUR_PROJECT.supabase.co
SUPABASE_SERVICE_KEY=eyJ...   # service_role key (secret)
```

**Client** (`client/.env`):
```
VITE_SUPABASE_URL=https://YOUR_PROJECT.supabase.co
VITE_SUPABASE_ANON_KEY=eyJ...   # anon public key
```

Use the **new project's** URL and keys — not ResNet's.

---

## 5. Import fellowship data

From the ResNet repo (or wherever `fellowships.csv` lives):

```bash
cd rexive/scripts
cp ../../SEM4/DBMS/project/fellowships.csv ./fellowships.csv   # adjust path

# server/.env must have SUPABASE_URL + SUPABASE_SERVICE_KEY set
python import-fellowships.py --csv fellowships.csv
```

This upserts ~1,900 rows with embeddings.

---

## 6. Backfill venue embeddings + vector indexes

```bash
python backfill-venue-embeddings.py
```

Then in Supabase SQL editor, run:

```
008_post_import_indexes.sql
```

---

## 7. Verify

```sql
SELECT COUNT(*) FROM venues;        -- expect ~75+
SELECT COUNT(*) FROM fellowships;   -- expect ~1900
SELECT COUNT(*) FROM research_area; -- expect 16
```

---

## Firebase (separate from Supabase)

Firebase Auth is independent — create a **new Firebase project** for Rexive (or reuse one), enable Google sign-in, and set `VITE_FIREBASE_*` in the client plus `firebase-admin.json` on the server.

---

## What is NOT in this database

ResNet tables are intentionally excluded: `post`, `comment`, `organization`, `job`, feed tables, etc. Rexive only ships venues, fellowships, users, profiles, and notifications.
