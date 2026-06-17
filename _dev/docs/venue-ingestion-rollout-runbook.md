# Venue Ingestion - Live Rollout Runbook

Operational steps to take the Trustable Venue Ingestion Pipeline from
"validated offline" to "running in production". Companion to
[`venue-ingestion-pipeline-plan.md`](./venue-ingestion-pipeline-plan.md) - the
plan explains *why*; this runbook is the *how*, in order.

> Golden rule: **no untrusted update reaches production automatically.** Every
> step below either writes to a staging table (proposals/quarantine) or is
> guarded by a human approval.

---

## 0. Prerequisites

Environment (set in `server/.env` for scripts, and on the API host for the cron):

| Variable | Used by | Notes |
|----------|---------|-------|
| `SUPABASE_URL`, `SUPABASE_SERVICE_KEY` | all scripts + API | service-role key (writes) |
| `OPENALEX_MAILTO` | `anchor_venues.py`, `sync_catalog.py` | faster OpenAlex pool |
| `GITHUB_TOKEN` | `deadline_refresh.py` | 5,000 req/hr for CCF/CFP files |
| `CRON_SECRET` | cron endpoints | shared secret in `x-cron-secret` |
| `REXIVE_REQUIRE_VERIFIED` | deadline cron | `true` (default) gates to verified venues |
| `ADMIN_EMAILS` | `/api/v1/admin/*` | comma-separated allow-list; empty = open (dev only) |

Install script deps once:

```bash
pip install supabase python-dotenv beautifulsoup4 pyyaml
```

Back up `venues` and `venue_events` before the first run (Supabase dashboard ->
Database -> Backups, or `pg_dump`).

---

## 1. Apply the trust substrate migration

```bash
# Supabase SQL editor, or:
psql "$SUPABASE_DB_URL" -f supabase/migrations/014_trust_substrate.sql
```

Idempotent. Creates `sync_runs`, `venue_raw_snapshots`, `venue_field_provenance`
(+ `venue_field_staleness` view), `venue_data_quarantine`, `venue_anchor_proposals`,
and `venues.identity_status` (default `unverified`).

**Watch for NOTICEs** like `Skipping unique index on venues.openalex_id: N
duplicate value(s) present`. That means the legacy enrichment script wrote
duplicate anchors. The anchor uniqueness guard is skipped until you clean them.
Find duplicates:

```sql
SELECT openalex_id, count(*) FROM venues
WHERE openalex_id <> '' GROUP BY openalex_id HAVING count(*) > 1;
```

Resolve (blank the wrong ones) and re-run the guard block, or let step 3 below
re-resolve them. Don't proceed to enforce uniqueness until clean.

Verify:

```sql
SELECT count(*) FROM venues WHERE identity_status = 'verified';  -- expect 0 here
SELECT to_regclass('public.sync_runs'), to_regclass('public.venue_data_quarantine');
```

---

## 2. Run the Anchor Pass (proposal mode - writes NOTHING to venues)

```bash
python scripts/anchor_venues.py --domain cs --mailto "$OPENALEX_MAILTO"
# omit --domain to run all; add --limit N for a smoke test first
```

This queries OpenAlex, scores matches, and writes rows to
`venue_anchor_proposals` classified as `proposed_verified` / `manual_review` /
`unanchored`. Production rows are untouched.

Sanity check the spread:

```sql
SELECT proposal_status, count(*) FROM venue_anchor_proposals GROUP BY 1;
```

If almost everything is `unanchored`, re-check name normalization / `--mailto`
before approving anything.

---

## 3. Approve high-confidence anchors (this is what flips venues to `verified`)

Audit first, approve second.

```bash
# Look at the safe tier
python scripts/approve_anchors.py list --status proposed_verified

# Spot-check ~20 by hand against OpenAlex before bulk approving.
# Dry-run the bulk approve:
python scripts/approve_anchors.py approve --status proposed_verified --dry-run

# Approve the safe tier (writes anchor + identity_status='verified' + provenance):
python scripts/approve_anchors.py approve --status proposed_verified --yes

# Work the grey zone individually:
python scripts/approve_anchors.py list   --status manual_review
python scripts/approve_anchors.py approve --ids 12,15,18
python scripts/approve_anchors.py reject  --ids 9,10 --note "wrong venue"
```

`approve_anchors.py` enforces anchor uniqueness (skips a proposal whose external
id is already held by another venue) - resolve those conflicts manually.

**Acceptance gate (from the plan):** aim for >= 80% of CS venues and >= 80% of
journals `verified`, with < 2% wrong-anchor rate on a manual audit sample
(n >= 50). Don't enable Pipeline A/B broadly until you're near this.

---

## 4. Pipeline B - trust-gated deadline sync

Already wired as a daily cron. During the transition you can loosen the
verified-only gate, then tighten it.

```bash
# Manual trigger (server must be running); require_verified defaults from env.
curl -X POST "$API/api/v1/cron/refresh-venue-deadlines" \
     -H "x-cron-secret: $CRON_SECRET"

# Loosen for one run (process unverified too -> everything risky is quarantined):
curl -X POST "$API/api/v1/cron/refresh-venue-deadlines?require_verified=false" \
     -H "x-cron-secret: $CRON_SECRET"
```

The response includes `sync_run_id`, `events_upserted`, `events_quarantined`,
`events_rejected`, `events_skipped`, `ambiguous_acronyms`. Expect a chunk of
quarantine on the first run - that's the trust gate working, not a bug.

Set `REXIVE_REQUIRE_VERIFIED=true` (default) once anchors are approved so only
identified venues auto-apply.

---

## 5. Pipeline A - catalog sync (verified venues only)

```bash
# Always dry-run first.
python scripts/sync_catalog.py --dry-run --mailto "$OPENALEX_MAILTO"

# Then for real (writes h_index/issn/full_name/website per the trust rules):
python scripts/sync_catalog.py --mailto "$OPENALEX_MAILTO" --limit 50
python scripts/sync_catalog.py --mailto "$OPENALEX_MAILTO"
```

Renames, ISSN conflicts, and website changes are quarantined rather than
auto-applied. h_index updates apply automatically.

---

## 6. Review the quarantine (CLI or UI)

**UI:** sign in as an `ADMIN_EMAILS` user -> sidebar **Operations -> Ingestion**
-> *Quarantine* tab. Approve/reject with one click; *Health* tab shows run
status and backlog.

**CLI:**

```bash
python scripts/review_quarantine.py list
python scripts/review_quarantine.py show 42
python scripts/review_quarantine.py approve --ids 42,43
python scripts/review_quarantine.py reject  --ids 9 --note "stale source"
```

Approve routes catalog fields to `venues.<field>` and deadline fields to
`venue_events.<field>`, records provenance, and marks the row resolved.

> After approving a `full_name` or `website` change, schedule an **embedding
> refresh** for that venue (both the CLI and UI flag which venue ids are dirty).

---

## 7. Observability + alerting

```bash
# Operator dashboard; exits non-zero if there are error alerts.
python scripts/ingestion_health.py
python scripts/ingestion_health.py --json        # machine-readable
python scripts/ingestion_health.py --warn-exit   # fail on warnings too

# Or via API (cron-secret) / the Health tab in the UI:
curl -X POST "$API/api/v1/cron/ingestion-health" -H "x-cron-secret: $CRON_SECRET"
```

Wire `ingestion_health.py` (or the cron endpoint) into your scheduler to alert
on: `pipeline_failed`, `pipeline_stale`, `parser_break`,
`high_quarantine_rate`, `quarantine_backlog`, `quarantine_stale`,
`anchor_backlog`.

A `parser_break` alert (source scanned records but applied none) is the early
warning that a site changed its HTML - fix the selector before data rots.

---

## Daily / weekly cadence (steady state)

| When | Action |
|------|--------|
| Daily (cron) | `refresh-venue-deadlines` then `ingestion-health` |
| Daily | glance at the **Health** tab; act on any error alert |
| 2-3x / week | clear the **Quarantine** backlog (keep oldest < 7d) |
| Weekly | `sync_catalog.py`; review new renames/website changes |
| Weekly | audit a sample (n >= 50) of newly applied records; target < 1% error |
| Monthly | re-run `anchor_venues.py` for newly added venues; approve |

---

## Rollback / safety

- **Bad anchor approved:** blank the column on `venues` and set
  `identity_status='unverified'`; the venue stops auto-syncing immediately.
- **Bad deadline applied:** `venue_field_provenance` + `venue_raw_snapshots`
  show the source and the verbatim payload for that `(venue, year, field)`.
- **Runaway source:** set `REXIVE_REQUIRE_VERIFIED=true` and/or pause the cron;
  nothing in quarantine is live until a human approves it.
- **Everything quarantined:** expected on first runs - it means the gate is
  doing its job. Work the backlog; it shrinks as anchors get approved.
