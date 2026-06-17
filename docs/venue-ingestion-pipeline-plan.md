# Trustable Venue Ingestion Pipeline — Plan

> Living document. Last updated: 2026-06-14.
> Scope: **venues only** (conferences + journals). Fellowships and papers are out of scope for this plan.

## Purpose

The current venue ingestion produces wrong data. This document is a single, agreed plan
to make venue ingestion **trustable**: APIs first, official sources second, scraping last,
manual review always available, and **no untrusted update reaches production automatically**.

It combines three independent reviews of the original ingestion idea:

- **Review A (architecture):** split catalog vs. deadline pipelines; add a one-time identity
  anchor pass; use confidence tiers + quarantine; don't over-build the stack.
- **Review B (idea critique):** field-level trust rules; provenance/confidence/staleness as
  first-class data; explicit anomaly rules; sequence the rollout.
- **Review C (code evidence):** concrete bugs in the live code that explain *why* data is wrong
  today — collision-blind matching, ungated writes, fuzzy identity resolution.

All three converged on the same conclusion: **the problem is identity resolution and trust
gating, not tooling.** Scrapy / Celery / Redis / Airflow would add infrastructure on top of
broken matching logic and fix none of the actual faults.

---

## Root-Cause Diagnosis

Three classes of fault are actively producing wrong data:

1. **Identity resolution is fuzzy and ungated** — wrong external IDs/keys enter the catalog
   with no human confirmation.
2. **Matching is collision-blind** — correct data attaches to the wrong venue.
3. **There is zero trust gating at write time** — low-confidence guesses overwrite good data.

### Evidence (live code)

| # | Fault | Location | Effect |
|---|-------|----------|--------|
| 1 | Acronym index drops collisions (`if key not in idx` — first venue wins) | `server/deadline_refresh.py:150` | Deadlines attributed to the wrong venue |
| 2 | `direct_website` returns the *earliest* future date on the page; keyword gate is page-wide, not proximity-based | `server/deadline_refresh.py:358` | Registration/notification/workshop dates stored as the submission deadline |
| 3 | `upsert_candidate` auto-applies every candidate; dedupe priority is per-run only | `server/deadline_refresh.py:412` | Low-confidence sources overwrite verified deadlines |
| 4 | Unauthenticated GitHub contents API (60 req/hr); silent `continue` on non-200 | `server/deadline_refresh.py:171` | Highest-confidence source (CCF) fails quietly; worse sources fill the gap |
| 5 | WikiCFP match is loose substring + first-row-wins, over HTTP | `server/deadline_refresh.py:274` | `AAAI` matches `WAAAI`/`AAAI Workshop`; arbitrary edition picked |
| 6 | Journal match accepts 50% unordered word overlap, first hit wins, no `verified` flag | `scripts/enrich_venue_catalog.py:263` | Wrong `openalex_id` / `issn` written — corrupts the anchor permanently |
| 7 | DBLP match compares only first 4 normalized chars | `scripts/enrich_venue_catalog.py:222` | Wrong `dblp_key`s, especially for derived acronyms |
| 8 | Crossref "confirmation" only logs publisher; validates nothing | `scripts/enrich_venue_catalog.py:320` | False confidence; no real guardrail |

---

## Design Principles

1. **Two separate pipelines.** Catalog facts and deadline facts have different sources, risk
   levels, update cadences, and validation rules. Never mix them in one write path.
2. **Anchor before sync.** A venue can only be auto-synced once it has a verified canonical
   identity. Anchors are authoritative external IDs (`openalex_id`, `dblp_key`, `issn`);
   official URL and aliases are matching aids, not anchors.
3. **APIs first, scraping last.** Prefer OpenAlex / DBLP / Crossref. Scraping is a targeted
   fallback, never the primary path, and is low-confidence by default.
4. **Field-level trust.** Different fields are owned by different sources and have different
   auto-update permissions.
5. **Provenance + confidence on every value.** Store where a value came from, when, and how
   confident the match was.
6. **Quarantine over silent writes.** Anything ambiguous, low-confidence, or anomalous goes to
   a review queue — it does not touch production.
7. **Postgres is the source of truth.** Embeddings/search are a derived layer refreshed only
   after a verified commit. Vector results return primary keys; facts come from Postgres.
8. **Right-size the stack.** ~2,000 venues = scheduled Python jobs (`httpx` + Pydantic +
   Supabase) + run logs. Add heavier infra only when real scale/reliability limits appear.

---

## Architecture

```text
External APIs / official pages
        │
        ▼
  Raw ingestion snapshot      ── stored verbatim, per source, timestamped
        │
        ▼
  Source-specific parser      ── deterministic XPath/CSS/YAML keys, no broad regex
        │
        ▼
  Strict schema validation    ── Pydantic v2: dates parse, URLs resolve, ISSN format
        │
        ▼
  Identity match (runtime)    ── match record to a venue by its STORED anchor;
                                 fuzzy resolution belongs to the Anchor Pass, not here
        │
        ▼
  Anomaly detection
        │
        ├── pass → Auto-apply ──────────► Postgres (source of truth)
        │                                       │
        ├── review needed → Quarantine ── human review → approve ─┘
        │                                       
        └── invalid → Reject + log (never written)

  Postgres commit
        │
        ▼
  Embedding / search refresh (async, post-commit; catalog changes only)
```

Always store the **raw snapshot**, the **parsed output**, and **field-level provenance**
separately so any value change is auditable after the fact.

---

## Pipeline A — Catalog Sync (stable facts)

Handles: `full_name`, `acronym`, `type`, `issn`, publisher, `dblp_key`, `openalex_id`, fields,
ranking metadata.

**Source priority:** OpenAlex `/sources` (journals + conferences) → DBLP `/search/venue` (CS
conferences) → Crossref `/journals/{issn}` (journals) → Manual (niche/no digital footprint).

**Field-level trust rules:**

| Field | Best source | Auto-update? | Rationale |
|-------|-------------|--------------|-----------|
| `openalex_id` | OpenAlex | Manual confirm on first set | Anchor; one wrong value corrupts the venue |
| `dblp_key` | DBLP | Strict match only | Anchor |
| `issn` | Crossref / OpenAlex | Yes, high confidence + cross-check | Stable identifier |
| `h_index`, `cited_by_count` | OpenAlex | Yes | Externally computed and low-risk |
| `full_name` | OpenAlex | With diff alert | Renames are rare; surface unexpected ones |
| `website` | OpenAlex / official | Review if changed | Domain changes = link rot or official move |
| `core_rank`, `ccf_tier` | CORE / CCF / manual lists | No (annual manual) | From published lists, not APIs |
| `field`, `domain` | Rexive-owned | No | We own this classification |

**Cadence:** weekly for anchored venues (OpenAlex limits are generous); monthly for
DBLP/Crossref enrichment. Always send a `mailto` on OpenAlex requests (polite pool) so the
primary source isn't silently rate-limited.

**Embedding refresh:** catalog field changes (`full_name`, `field`, `domain`) re-trigger the
venue embedding; deadline changes do **not** (embeddings derive from name/field text, not
dates).

---

## Pipeline B — Deadline Sync (volatile facts)

Handles: `submission_deadline`, `notification_date`, `conference_date`, `location`.

**Rolling venues:** venues with `accepts_submissions_year_round = true` are excluded from
deadline sync entirely and are never flagged stale for a missing deadline.

**Source confidence tiers:**

| Tier | Source | Confidence | Auto-apply? |
|------|--------|------------|-------------|
| 1 | CCF-Deadlines YAML (authenticated GitHub) | High | Yes |
| 2 | Official CFP / official venue page with deterministic parser | Medium-high | Yes, only if no Tier-1 value exists and anomaly checks pass |
| 3 | WikiCFP, matched by canonical acronym/name/URL heuristics | Medium-low | Quarantine on conflict or weak match |
| 4 | Direct website generic parser | Low | Quarantine by default |

DBLP is **not** treated as a true deadline source. It is useful for identity validation,
venue-series confirmation, and future proceedings ingestion, but it should not be relied on
for submission deadlines.

**Anomaly rules (checked before any write):**

- Deadline shifts more than `MAX_DEADLINE_DRIFT_DAYS` (single configurable constant, default
  75) vs. the previous year's equivalent → quarantine.
- Proposed deadline is in the past and would overwrite a future deadline → reject.
- New deadline for an **unverified** venue → quarantine.
- Deadline disappears (source returns nothing) → do **not** delete; flag staleness.
- Lower-confidence source conflicts with an existing higher-confidence value → keep the
  higher; log the conflict.
- Website parser finds multiple labeled dates → classify labels first (`abstract`,
  `full_paper`, `submission`, `notification`, `camera_ready`, `registration`) and map each
  date to the correct field. For `submission_deadline`, prefer `full_paper`/`submission`
  labels over `abstract`; never choose simply by earliest/latest page date.

---

## The Anchor Pass (one-time prerequisite)

Before any pipeline runs reliably, every venue needs a **resolved identity status** (not
necessarily `verified` — niche/manual venues may legitimately stay `unverified`). The anchor
pass must run in **proposal mode first**: it should create candidate anchors and confidence
scores, not directly overwrite production venue rows.

Two distinct status fields are involved — do not conflate them:

- **Proposal status** (lives in the anchor-proposals table): `proposed_verified` /
  `manual_review` / `unanchored`.
- **Identity status** (lives on `venues`): `verified` / `unverified`, set only after approval.

For each venue: query OpenAlex by name + acronym, confirm with strict name comparison
(ordered token-set ratio, not 50% unordered overlap), cross-check ISSN where applicable, and:

- propose the external ID(s) if confident → **proposal status = `proposed_verified`**;
- weak or conflicting match → **proposal status = `manual_review`**;
- no match → **proposal status = `unanchored`**.

After human approval, approved anchors are written to `venues` and the venue's **identity
status** becomes `verified`. Only `verified` venues are eligible for auto-sync. Everything
else stays `unverified` and routes all proposed changes to quarantine.

---

## Required Data / Schema Additions

- **Field-level provenance + confidence on each synced value** — store provenance separately
  from the current factual row so mixed-source records are representable. For example,
  `submission_deadline` can come from CCF while `location` comes from WikiCFP on the same
  event.
- **`venue_field_provenance` table (single source of provenance + freshness)** — keyed by
  `venue_id`, optional `event_year`, `field_name`. Columns: `source`, `confidence`,
  `raw_snapshot_id`, `parsed_value`, `observed_at`, `applied_at`, optional `expires_at`. This
  one table both prevents a later run from silently downgrading a verified field **and**
  answers staleness questions. Staleness is a *view* over this table, not a separate table.
- **`venue_data_quarantine` table** — `venue_id, field_name, proposed_value, current_value,
  source, confidence, reason, status (pending/approved/rejected), created_at`. (A
  `quarantine.csv` already exists for the offline catalog work; this is the runtime
  equivalent.)
- **`venue_anchor_proposals` table** — anchor pass output: `venue_id, external_id_type,
  external_id, match_confidence, proposal_status (proposed_verified/manual_review/unanchored),
  reviewed_by, reviewed_at`.
- **Identity status on `venues`** — `identity_status`: `verified` | `unverified` (set to
  `verified` only after an anchor proposal is approved).
- **Anchor uniqueness/conflict constraints** — one approved `openalex_id`, `dblp_key`, or
  `issn` cannot point to multiple venues; one venue may have multiple approved anchor types;
  competing approved proposals for the same `(venue_id, external_id_type)` are mutually
  exclusive.
- **Field-level staleness** — derived from `venue_field_provenance` (above), so a fresh
  catalog sync cannot hide a stale deadline, or vice versa. No separate table needed.
- **Change history** — field-level history for important fields (`venue_updates_log` already
  exists for deadlines; extend the pattern to catalog fields).
- **Run log (`sync_runs`)** — per-run success/failure counts and per-source stats for
  observability and parser-break alerting.

---

## Concrete Fixes (highest leverage first)

1. **Collision-aware matching** — match by `dblp_key` / `openalex_id` first; fall back to
   acronym only when no anchor exists, and key the fallback by `(domain, acronym)`. *(Fault 1, 5, 7)*
2. **Trust gating in `upsert_candidate`** — consult field-level provenance before applying a
   candidate; never let a lower-confidence source overwrite a higher-confidence field value;
   quarantine `direct_website` results and anomalies. *(Faults 2, 3)*
3. **Anchor proposals + `match_confidence` in enrichment** — raise the journal threshold well
   above 50%, require ordered token-set ratio + ISSN cross-check, and write candidate statuses
   instead of committing the first hit. *(Faults 6–8)*
4. **Authenticate GitHub + proximity-aware website parser** — add `GITHUB_TOKEN` (5,000 req/hr)
   and use the git tree API instead of N file fetches; require the date to appear within N
   characters of a deadline keyword, classify the nearby label, and map it to the correct
   event field. *(Faults 3, 4)*
5. **Make Crossref actually validate** — confirm the journal title at that ISSN matches the
   venue; otherwise discard. *(Fault 8)*

---

## Rollout Sequence

1. **Add the trust substrate first** — create `sync_runs`, raw snapshots, quarantine/proposals,
   identity status, and field-level provenance. This prevents the anchor pass from recreating
   the same silent-corruption problem.
2. **Run Anchor Pass in proposal mode** — classify candidate anchors as `proposed_verified` /
   `manual_review` / `unanchored`; do not write missing `openalex_id`, `dblp_key`, or `issn`
   directly to production rows.
3. **Manually approve high-confidence anchors** — approved anchors are written to `venues`
   and the venue becomes `verified`.
4. **Pipeline B trust gating + anomaly detection** — deadline refresh already runs daily;
   making it confidence- and quarantine-aware is the biggest data-trust win.
5. **Pipeline A (catalog sync) for `verified` venues only** — don't sync metadata for venues
   you can't reliably identify.
6. **Wire the quarantine review workflow** — filtered admin view or weekly digest of pending
   items; a human approves/rejects.
7. **Observability + alerting** — `sync_runs` dashboard; alert when a parser starts failing
   validation so selectors get fixed before data rots.
8. **Revisit heavier infra only if needed** — Scrapy/Airflow/Redis only when scale or
   reliability genuinely demand it.

---

## Acceptance Criteria (definition of done per phase)

| Phase | Metric | Target |
|-------|--------|--------|
| Anchor Pass | Venues with `identity_status = verified` after review | ≥ 80% of CS, ≥ 80% of journals |
| Anchor Pass | Wrong-anchor rate on a manual audit sample (n≥50) | < 2% |
| Pipeline B | Deadlines sourced from Tier 1–2 (vs. scraping) | ≥ 70% |
| Pipeline B | Quarantine false-positive rate (good data wrongly held) | < 15% |
| Pipeline A | Required catalog fields with `applied_at` < 30 days | ≥ 95% |
| Overall | Production deadline error rate on audit sample | < 1% |

Audit samples are taken weekly from newly approved anchors and newly applied deadline/catalog
updates. Samples should cover both auto-applied records and records approved from quarantine.

---

## Stack Decision

| Need | Tool | Not |
|------|------|-----|
| API fetching | `httpx` (async) | Scrapy |
| Validation | Pydantic v2 strict models | — |
| Scheduling | Railway cron / FastAPI cron endpoint | Airflow / Prefect |
| Queue/workers | Not needed at current scale | Celery + Redis/RabbitMQ |
| Source of truth | Supabase / PostgreSQL | vector DB as facts store |
| Quarantine | One Supabase table + admin view | — |
| Observability | `venue_deadline_sources` + new `sync_runs` log | — |

---

## Guiding Principle

**APIs first, official sources second, scraping last, manual review always available, and no
untrusted update reaches production automatically.**
