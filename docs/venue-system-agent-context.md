# Rexive Venue System — Agent Context

> **Purpose:** Handoff document for any agent continuing work on the Rexive venues feature.  
> **Last updated:** 2026-05-25  
> **Read this first** before editing venue-related code, migrations, ETL, or cron jobs.

---

## 1. What Rexive Venues Does

Rexive helps researchers **discover, follow, and track** academic venues (conferences + journals):

- Browse/filter **1,714 multi-domain venues** (CS, medicine, business, etc.)
- Follow venues → sidebar archive + notifications
- See **submission deadlines**, countdown timers, event timelines
- Get notified when deadlines change or new papers appear
- Vector discovery on homepage (`match_discovery` RPC includes venues)

Two data layers exist:

| Layer | Location | Role |
|-------|----------|------|
| **Offline catalog** | `data/venues/*.csv` | Source of truth for venue metadata; maintained by Python ETL |
| **Runtime DB** | Supabase `venues` + related tables | What the app reads/writes at runtime |

---

## 2. Architecture

```mermaid
flowchart TB
  subgraph offline [Offline ETL]
    legacy[conferences_database.legacy.csv]
    catalog[data/venues/catalog.csv]
    aliases[data/venues/aliases.csv]
    scripts[scripts/*.py]
    legacy --> scripts --> catalog
    scripts --> aliases
  end

  subgraph import [One-shot / re-import]
    importScript[scripts/import_venue_catalog.py]
    catalog --> importScript
    aliases --> importScript
  end

  subgraph db [Supabase PostgreSQL]
    venues[(venues)]
    events[(venue_events)]
    aliases_t[(venue_aliases)]
    sources[(venue_deadline_sources)]
    updates[(venue_updates_log)]
    follows[(user_follows)]
    papers[(paper + paper_venue)]
    importScript --> venues
    importScript --> aliases_t
  end

  subgraph cron [Daily Cron - external Railway]
    refreshEP["POST /api/v1/cron/refresh-venue-deadlines"]
    remindEP["POST /api/v1/cron/deadline-reminders"]
    engine[server/deadline_refresh.py]
    refreshEP --> engine
    engine --> events
    engine --> sources
  end

  subgraph sources [Deadline Sources]
    ccf[CCF-Deadlines GitHub YAML]
    wikicfp[WikiCFP HTML crawler]
    direct[Direct website regex]
    ccf --> engine
    wikicfp --> engine
    direct --> engine
  end

  subgraph runtime [FastAPI + React]
    api[server/venues.py]
    ui[client/components/venues/*]
    api --> ui
    venues --> api
    events --> api
    updates --> api
  end

  events -->|trigger on change| notifications[(notification + reminder_jobs)]
```

---

## 3. Tech Stack (Venue-Relevant)

| Layer | Path | Tech |
|-------|------|------|
| Frontend | `client/` | Vite 5, React 19, TypeScript, Tailwind |
| API | `server/` | FastAPI, Supabase Python client |
| DB | `supabase/migrations/` | PostgreSQL + pgvector (384-dim) |
| Embeddings | `server/embeddings.py` | `all-MiniLM-L6-v2` |
| Auth | Firebase JWT on follow/unfollow | `server/auth.py` |

---

## 4. Database Schema

### Migration apply order

Run in Supabase SQL editor **in this order**:

| # | File | Venue-related content |
|---|------|----------------------|
| 1 | `001_core_users_profile.sql` | `VenueUpdate` notification type |
| 2 | `002_venues_base.sql` | `venues`, `venue_events`, `user_follows`, `paper`, `paper_venue`, paper notify trigger |
| 3 | `003_venues_v2_schema.sql` | Extended columns, `research_area`, `venue_research_area`, `list_venues_filtered`, `list_venue_papers` RPCs |
| 4 | `004_venues_v2_seed.sql` | ~75 CS flagship venues + 16 CS research areas |
| 5 | `005_fellowships.sql` | (fellowships — not venues) |
| 6 | `006_vector_rpcs.sql` | `match_venues`, `match_discovery` |
| 7 | `007_notifications_reminders.sql` | `reminder_jobs` (supports `item_type='venue'`) |
| 8 | **Import catalog** | `python scripts/import_venue_catalog.py` |
| 9 | `008_post_import_indexes.sql` | IVFFlat index on `venues.embedding` |
| 10 | `009_venues_extended.sql` | `venue_key`, domain columns, `venue_aliases`, 14 domain research areas |
| 11 | `010_deadline_tracking.sql` | `venue_deadline_sources`, `venue_updates_log`, event change trigger, `list_venues_filtered` v2 |
| 12 | `011_fix_venue_key_constraint.sql` | Fix: partial unique index → `UNIQUE CONSTRAINT` on `venue_key` (required for PostgREST upsert) |

### Core tables

#### `venues`

Key columns (not exhaustive):

| Column | Notes |
|--------|-------|
| `id` | UUID PK |
| `venue_key` | Stable slug from catalog, e.g. `neurips` — **UNIQUE CONSTRAINT** |
| `type` | `conference` \| `journal` |
| `acronym`, `full_name` | Display; `acronym` has unique index `idx_venues_acronym` |
| `core_rank`, `ccf_tier`, `h_index`, `field`, `website` | Rank/metadata |
| `dblp_key`, `openalex_id` | External IDs |
| `domain`, `subfield` | From catalog taxonomy |
| `country_scope`, `submission_model`, `source`, `source_quality`, `notes` | Catalog provenance |
| `accepts_submissions_year_round` | Boolean; journals often true |
| `embedding` | `vector(384)` |
| `catalog_imported_at` | Set by import script |

#### `venue_events`

One row per `(venue_id, year)`:

- `submission_deadline`, `notification_date`, `conference_date`, `location`
- Populated by `server/deadline_refresh.py` cron

#### `venue_aliases`

Search aliases from `data/venues/aliases.csv`:

- `venue_id`, `alias`, `normalized_alias`
- Used by `list_venues_filtered` v2 for `p_q` search

#### `venue_deadline_sources`

Raw fetch audit per `(venue_id, source)`:

- `source`: `ccf_deadlines` \| `wikicfp` \| `direct_website`
- `raw_data` JSONB, `fetched_at`

#### `venue_updates_log`

Field-level change history:

- `field`: `submission_deadline`, `notification_date`, `conference_date`
- Written by DB trigger `on_venue_event_change` on `venue_events` INSERT/UPDATE

#### `user_follows`

`(user_id, venue_id)` — toggle via API

#### `research_area` + `venue_research_area`

- 16 CS sub-areas (ml, cv, nlp, …) from seed migration
- 14 top-level domain slugs (medicine, computer_science, …) from migration 009
- Import script links venues to domain via `venue_research_area`

### DB triggers (important)

| Trigger | Table | Behavior |
|---------|-------|----------|
| `trg_venue_paper_notify` | `paper_venue` INSERT | Notifies followers of new papers (`VenueUpdate`) |
| `trg_venue_event_change` | `venue_events` INSERT/UPDATE | Logs to `venue_updates_log`, notifies followers, schedules 7/3/1-day `reminder_jobs` |
| `fellowship_follow_reminders` | `user_fellowship_follows` | **Fellowships only** — no equivalent venue follow trigger yet |

### RPCs

| RPC | Purpose |
|-----|---------|
| `list_venues_filtered(...)` | Browse with filters; v2 adds `has_deadline_update`, `last_update_at`, alias search, sort `recently_updated` |
| `list_venue_papers(...)` | Paginated proceedings |
| `get_venue_paper_years(...)` | Distinct years |
| `match_venues(...)` | Vector similarity |
| `match_discovery(...)` | Homepage feed (venues + fellowships) |

---

## 5. Offline Catalog (`data/venues/`)

| File | Rows | Purpose |
|------|------|---------|
| `catalog.csv` | 1,714 | Canonical venue list — **do not edit casually**; use ETL scripts |
| `aliases.csv` | 1,740 | Search alias variants |
| `domains.csv` | 49 | 14 domains + subfields taxonomy |
| `quarantine.csv` | 17 | Low-confidence rows — **never import** |
| `enrichment_log.csv` | ~1,030 | Audit trail from enrichment |
| `validation_report.json` | — | Phase 5 validation output |

### Catalog column → DB mapping

See [`docs/venue-catalog-overhaul.md`](venue-catalog-overhaul.md) for full column defs. Import mapping:

| catalog | `venues` |
|---------|----------|
| `venue_key` | `venue_key` |
| `acronym` | `acronym` |
| `full_name` | `full_name` |
| `type` | `type` |
| `rank_tier` | `core_rank` |
| `website` | `website` |
| `subfield` or `domain` | `field` (display) + `domain`/`subfield` columns |
| `dblp_key` | `dblp_key` |
| `openalex_id` | `openalex_id` |
| CCF rank | `ccf_tier` |

### ETL scripts (`scripts/`)

| Script | Phase | Purpose |
|--------|-------|---------|
| `normalize_venue_catalog.py` | 1 | Legacy CSV → `data/venues/*` |
| `enrich_venue_catalog.py` | 2 | CCF-Deadlines, DBLP, OpenAlex, Crossref APIs → enrich catalog |
| `build_venue_aliases.py` | 3 | Build `aliases.csv` |
| `add_domain_venues.py` | 4 | Append curated non-CS venues |
| `validate_venue_catalog.py` | 5 | Validation → `validation_report.json` |
| **`import_venue_catalog.py`** | **Import** | **CSV → Supabase** (venues, aliases, research areas, embeddings) |
| `backfill-venue-embeddings.py` | — | Re-embed all venues in DB |

### Import script behavior & gotchas

**File:** `scripts/import_venue_catalog.py`

```powershell
cd h:\rexive
python scripts/import_venue_catalog.py --dry-run          # preview
python scripts/import_venue_catalog.py                    # full import + embeddings (~5-10 min)
python scripts/import_venue_catalog.py --no-embeddings    # fast re-run
python scripts/import_venue_catalog.py --limit 50         # test subset
```

**Known collision:** ~81 venues from `004_venues_v2_seed.sql` pre-exist with same `acronym` but no `venue_key`. Import uses:

1. Upsert on `venue_key` (requires migration `011` unique constraint)
2. Fallback: UPDATE-by-`acronym` when `idx_venues_acronym` conflict

**Current import status (2026-05-25):** Successfully resolved **1,714 venue ids**, 1,740 aliases, research area links. Embeddings generated for 1,633 on first run; re-run with `--no-embeddings` completed merge.

Requires env vars from `server/.env`: `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`.

---

## 6. API Routes

**Router:** `server/venues.py` — prefix `/api/v1/venues`

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/` | None | List/filter venues via `list_venues_filtered` RPC |
| GET | `/areas` | None | Research area taxonomy |
| GET | `/followed/{user_id}` | Optional JWT | Followed venues + `has_new_papers`, `has_deadline_update` |
| GET | `/{venue_id}` | None | Detail, events, papers, `recent_updates` |
| GET | `/{venue_id}/updates` | None | Paginated `venue_updates_log` |
| GET | `/{venue_id}/papers` | None | Paginated papers RPC |
| GET | `/{venue_id}/papers/years` | None | Distinct proceedings years |
| GET | `/{venue_id}/related-papers` | None | Field-based ILIKE match (not official proceedings) |
| POST | `/{venue_id}/follow` | JWT required | Toggle follow |

**Query params for list:** `type`, `core_tier[]`, `area_slug[]`, `q`, `open_submission`, `sort` (`acronym`|`tier`|`deadline_soonest`|`recently_updated`), `limit`, `offset`

**Cron routes:** `server/notifications.py` — prefix `/api/v1`

| Method | Path | Header | Description |
|--------|------|--------|-------------|
| POST | `/cron/refresh-venue-deadlines` | `X-Cron-Secret` | Runs multi-source deadline fetch + upsert |
| POST | `/cron/deadline-reminders` | `X-Cron-Secret` | Sends due `reminder_jobs` as notifications |

**Env:** `CRON_SECRET` in `server/.env`

---

## 7. Deadline Refresh Engine

**File:** `server/deadline_refresh.py`  
**Entry:** `run_all(supabase, wikicfp_limit=100, direct_limit=15, skip_wikicfp=False, skip_direct=False)`

### Source priority (deduped per venue+year)

| Priority | Source | Coverage | Method |
|----------|--------|----------|--------|
| 1 | `ccf_deadlines` | ~200 CS ranked conferences | GitHub API → ccfddl/ccf-deadlines YAML |
| 2 | `wikicfp` | Fallback conferences | HTTP + BeautifulSoup; rate 2s/req; default limit 100 acronyms |
| 3 | `direct_website` | Last resort | Regex date extraction from `venue.website`; default limit 15/run |

### Flow

1. Load all `type=conference` venues where `accepts_submissions_year_round=false`
2. Build acronym index (normalized acronym + dblp slug)
3. Fetch candidates from each source
4. Dedupe by `(venue_id, year)` keeping highest-priority source
5. Upsert `venue_events`; store raw payload in `venue_deadline_sources`
6. DB trigger handles notifications + reminders on actual changes

### Dependencies

```
pyyaml>=6.0.1
beautifulsoup4>=4.12.3
httpx>=0.27.0
```

In `server/requirements.txt`.

### Performance note

First manual run can take **5–15+ minutes** because:
- CCF-Deadlines: ~10 GitHub API calls + ~200 YAML file fetches at 1 req/s
- WikiCFP: up to 100 searches at 2s each (~3+ min alone)

Consider adding `skip_wikicfp=True` for faster dev testing, or lowering limits.

### Not yet implemented (from original plan)

- DBLP API as deadline proxy
- OpenAlex activity signals for journals
- Playwright headless crawl for complex sites
- Setting `rexive.refresh_source` session var (trigger logs source as `manual` today)
- Background job queue / incremental refresh

---

## 8. Frontend

### Routes (`client/App.tsx`)

| Route | Component |
|-------|-----------|
| `/venues` | `VenuesBrowse.tsx` |
| `/venues/:id` | `VenueDashboard.tsx` |

### Components

| File | Role |
|------|------|
| `client/components/venues/VenuesBrowse.tsx` | Filter bar, venue cards, follow, deadline badges, "Updated" badge |
| `client/components/venues/VenueDashboard.tsx` | Hero, countdown, timeline, papers tabs, recent update banner |
| `client/components/venues/ArchiveSection.tsx` | Sidebar followed venues + countdown badges |
| `client/components/layout/Sidebar.tsx` | Embeds `ArchiveSection` |
| `client/components/home/ForYouHome.tsx` | Discover feed includes venues |

### API client

**File:** `client/services/venueService.ts`

Key exports: `fetchAllVenues`, `fetchVenueDetail`, `fetchVenueUpdates`, `fetchFollowedVenues`, `toggleFollowVenue`, etc.

### Types

**File:** `client/types.ts`

- `Venue`, `VenueEvent`, `VenueUpdate`, `VenueFilters`, `VenuePaper`
- `Venue.has_deadline_update`, `Venue.recent_updates`, `Venue.last_update_at`

---

## 9. Notifications

### Types

- `VenueUpdate` — new papers or deadline changes
- `DeadlineReminder` — 7/3/1 days before deadline

### When venue deadline changes

1. `trg_venue_event_change` fires
2. Inserts into `venue_updates_log`
3. Inserts `notification` for each follower
4. Creates `reminder_jobs` at 7/3/1 days before new deadline

### Gap: venue follow does NOT auto-schedule reminders

`007_notifications_reminders.sql` only has triggers on `user_fellowship_follows`. When a user follows a venue that already has a future deadline, reminders are **not** created until the next deadline refresh changes the event. **Future work:** add `create_venue_reminders` trigger on `user_follows` INSERT.

---

## 10. How to Run Locally

### Terminals needed

```powershell
# Terminal 1 — frontend
cd h:\rexive\client
npm run dev          # http://localhost:5173

# Terminal 2 — API
cd h:\rexive\server
pip install -r requirements.txt
python main.py       # http://localhost:8000
```

### Manual deadline refresh (PowerShell)

**Do NOT use bare `curl` on Windows** — it's an alias for `Invoke-WebRequest`. Use:

```powershell
Invoke-RestMethod `
  -Method POST `
  -Uri "http://localhost:8000/api/v1/cron/refresh-venue-deadlines" `
  -Headers @{ "X-Cron-Secret" = "YOUR_CRON_SECRET_FROM_server/.env" }
```

Or with curl.exe:

```powershell
curl.exe -X POST "http://localhost:8000/api/v1/cron/refresh-venue-deadlines" -H "X-Cron-Secret: YOUR_CRON_SECRET"
```

Expected response shape:

```json
{
  "venues_scanned": 1345,
  "candidates_found": 180,
  "events_upserted": 180,
  "events_changed": 180,
  "sources_written": 180,
  "errors": []
}
```

**Note:** Request may hang 5–15 min — that's normal for first run.

### Health check

```powershell
Invoke-RestMethod http://localhost:8000/health
```

---

## 11. Production Cron (Railway)

| Job | Schedule | Endpoint |
|-----|----------|----------|
| Deadline refresh | `0 6 * * *` (06:00 UTC) | `POST /api/v1/cron/refresh-venue-deadlines` |
| Reminder send | `0 9 * * *` (09:00 UTC) | `POST /api/v1/cron/deadline-reminders` |

Both require header: `X-Cron-Secret: <CRON_SECRET>`

---

## 12. File Index (Venue System)

```
h:\rexive\
├── data/venues/
│   ├── catalog.csv              # 1,714 venues
│   ├── aliases.csv
│   ├── domains.csv
│   ├── quarantine.csv
│   ├── enrichment_log.csv
│   └── validation_report.json
├── docs/
│   ├── venue-catalog-overhaul.md    # ETL runbook (Phases 1-5)
│   └── venue-system-agent-context.md  # THIS FILE
├── scripts/
│   ├── import_venue_catalog.py      # CSV → Supabase
│   ├── enrich_venue_catalog.py
│   ├── normalize_venue_catalog.py
│   ├── build_venue_aliases.py
│   ├── validate_venue_catalog.py
│   └── backfill-venue-embeddings.py
├── server/
│   ├── main.py
│   ├── venues.py                    # Venue API routes
│   ├── deadline_refresh.py          # Multi-source deadline engine
│   ├── notifications.py             # Cron + notification routes
│   ├── embeddings.py
│   ├── discover.py                  # match_discovery includes venues
│   └── requirements.txt
├── client/
│   ├── App.tsx
│   ├── types.ts
│   ├── services/venueService.ts
│   └── components/venues/
│       ├── VenuesBrowse.tsx
│       ├── VenueDashboard.tsx
│       └── ArchiveSection.tsx
└── supabase/migrations/
    ├── 002_venues_base.sql
    ├── 003_venues_v2_schema.sql
    ├── 004_venues_v2_seed.sql
    ├── 006_vector_rpcs.sql
    ├── 008_post_import_indexes.sql
    ├── 009_venues_extended.sql
    ├── 010_deadline_tracking.sql
    └── 011_fix_venue_key_constraint.sql
```

---

## 13. Conventions for Agents

1. **Catalog changes** → edit ETL scripts + re-run validate → re-import; don't hand-edit 1,714 CSV rows.
2. **Schema changes** → new numbered migration in `supabase/migrations/`; never edit applied migrations in prod.
3. **PostgREST upserts** require real `UNIQUE CONSTRAINT`, not partial unique indexes (see migration 011 lesson).
4. **Acronym uniqueness** — catalog may have acronym collisions across domains; DB has global unique on `acronym`. Import handles legacy seed collision via acronym UPDATE fallback.
5. **Official papers only** — `_OFFICIAL_SOURCES = ["dblp", "manual_official"]` in `venues.py`; related papers tab is explicitly non-official.
6. **Rate limits** — external API/crawler calls must stay throttled (1–2 req/s).
7. **Cron auth** — all cron endpoints check `X-Cron-Secret` header against `CRON_SECRET` env var.
8. **Minimize scope** — venue system is large; prefer focused diffs per task.

---

## 14. Known Issues & Backlog

### Bugs / gaps

- [ ] Venue follow doesn't schedule reminders on follow (only on deadline change trigger)
- [ ] `deadline-reminders` cron: venue path now reads deadline from `venue_events` (fixed in notifications.py) — verify in prod
- [ ] First deadline refresh is slow; WikiCFP scans arbitrary acronym index keys — tune to only scan venues missing CCF data
- [ ] `list_venues_filtered` v2 requires migration 010; API has fallback for missing RPC
- [ ] README.md migration table is stale (missing 008–011 and catalog import step)
- [ ] Trigger `on_venue_event_change` logs `source` as `manual` (session var not set from Python)

### Feature backlog (from original plan)

- [ ] DBLP API integration in deadline refresh
- [ ] OpenAlex journal activity monitoring
- [ ] Playwright crawl for venues with known websites but no API data
- [ ] Paper ingestion pipeline (live DBLP proceedings crawl) — `ingestion_source` column exists, no runtime crawler
- [ ] Expand CS URL/DBLP coverage via `enrich_venue_catalog.py` Phase 2 (currently ~17% CS coverage)
- [ ] Domain filter in UI (14 domains exist in DB but browse filters use CS `research_area` slugs)
- [ ] `venue_key` on legacy seed rows — run import with acronym fallback or manual UPDATE
- [ ] Railway cron setup for `refresh-venue-deadlines` (documented but may not be deployed)

### Data quality targets (from runbook)

| Metric | Current | Target |
|--------|---------|--------|
| Total catalog rows | 1,714 | — |
| CS URL/DBLP coverage | ~17% | ≥70% (run Phase 2 enrich) |
| Journal ISSN/OpenAlex | ~18% | ≥80% |
| Validation errors | 0 | 0 |

---

## 15. Related Docs

- [`docs/venue-catalog-overhaul.md`](venue-catalog-overhaul.md) — ETL phases, column definitions, quarantine policy
- [`supabase/FRESH_DATABASE_SETUP.md`](../supabase/FRESH_DATABASE_SETUP.md) — Full DB bootstrap
- [`README.md`](../README.md) — Project quick start (needs venue section update)

---

## 16. Quick Debugging Checklist

| Symptom | Check |
|---------|-------|
| No venues in UI | Supabase `venues` count; API `GET /api/v1/venues` |
| Import fails `42P10` | Migration 011 applied? |
| Import fails `23505` acronym | Expected for legacy seed; acronym fallback should handle — check script version |
| No deadlines showing | Run cron refresh; check `venue_events` table |
| No "Updated" badges | Check `venue_updates_log`; trigger from migration 010 applied? |
| Cron 401 | `X-Cron-Secret` header matches `CRON_SECRET` in `server/.env` |
| Cron hangs | Normal for first run; check server logs; try with WikiCFP skipped in code |
| Search misses aliases | Migration 010 RPC v2 + `venue_aliases` populated? |

---

*End of agent context. When making significant changes, update this file.*
