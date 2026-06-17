-- ===================================================================
-- 014_trust_substrate.sql
-- Phase 1 of the Trustable Venue Ingestion Pipeline.
-- See docs/venue-ingestion-pipeline-plan.md (Rollout step 1).
--
-- Adds the trust substrate that must exist BEFORE the Anchor Pass and
-- the confidence/quarantine-aware sync pipelines run:
--   1. sync_runs                 – per-run observability (every pipeline run)
--   2. venue_raw_snapshots       – verbatim source payloads (audit trail)
--   3. venue_field_provenance    – field-level provenance + freshness
--                                  (staleness is a VIEW over this table)
--   4. venue_data_quarantine     – proposed changes held for human review
--   5. venue_anchor_proposals    – Anchor Pass output (proposal mode)
--   6. venues.identity_status    – verified | unverified
--   7. anchor uniqueness guards  – one external id -> at most one venue
--
-- Run AFTER 013_taxonomy_labels.sql.  Idempotent.
-- ===================================================================

-- ─── 1. sync_runs ─────────────────────────────────────────────────────────────
-- One row per pipeline execution. Powers the observability dashboard and
-- parser-break alerting.
CREATE TABLE IF NOT EXISTS sync_runs (
  id                   BIGSERIAL   PRIMARY KEY,
  pipeline             TEXT        NOT NULL,            -- 'anchor' | 'catalog' | 'deadline'
  source               TEXT,                            -- 'openalex' | 'ccf_deadlines' | ...
  status               TEXT        NOT NULL DEFAULT 'running'
                                   CHECK (status IN ('running', 'success', 'failed')),
  started_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
  finished_at          TIMESTAMPTZ,
  records_scanned      INT         NOT NULL DEFAULT 0,
  records_applied      INT         NOT NULL DEFAULT 0,
  records_quarantined  INT         NOT NULL DEFAULT 0,
  records_rejected     INT         NOT NULL DEFAULT 0,
  errors               JSONB       NOT NULL DEFAULT '[]'::jsonb,
  stats                JSONB       NOT NULL DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_sync_runs_pipeline   ON sync_runs(pipeline, started_at DESC);
CREATE INDEX IF NOT EXISTS idx_sync_runs_started_at ON sync_runs(started_at DESC);
CREATE INDEX IF NOT EXISTS idx_sync_runs_status     ON sync_runs(status);

ALTER TABLE sync_runs ENABLE ROW LEVEL SECURITY;
DO $$ BEGIN
  CREATE POLICY "sync_runs_public_read" ON sync_runs FOR SELECT USING (true);
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

-- ─── 2. venue_raw_snapshots ───────────────────────────────────────────────────
-- Verbatim payload from a source, stored separately from the parsed value so
-- any later value change is auditable. venue_id is nullable because a snapshot
-- can be captured before a record is matched to a venue.
CREATE TABLE IF NOT EXISTS venue_raw_snapshots (
  id           BIGSERIAL   PRIMARY KEY,
  venue_id     UUID        REFERENCES venues(id) ON DELETE SET NULL,
  sync_run_id  BIGINT      REFERENCES sync_runs(id) ON DELETE SET NULL,
  source       TEXT        NOT NULL,
  url          TEXT,
  raw_data     JSONB,
  http_status  INT,
  fetched_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_vrs_venue      ON venue_raw_snapshots(venue_id, fetched_at DESC);
CREATE INDEX IF NOT EXISTS idx_vrs_sync_run   ON venue_raw_snapshots(sync_run_id);
CREATE INDEX IF NOT EXISTS idx_vrs_fetched_at ON venue_raw_snapshots(fetched_at DESC);

ALTER TABLE venue_raw_snapshots ENABLE ROW LEVEL SECURITY;
DO $$ BEGIN
  CREATE POLICY "vrs_public_read" ON venue_raw_snapshots FOR SELECT USING (true);
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

-- ─── 3. venue_field_provenance ────────────────────────────────────────────────
-- Single source of provenance AND freshness for every synced field.
-- Keyed by (venue_id, event_year, field_name) where event_year is NULL for
-- catalog fields and set for per-year deadline fields. Prevents a later,
-- lower-confidence run from silently downgrading a verified field. Staleness
-- questions are answered by the view defined below — NOT a separate table.
CREATE TABLE IF NOT EXISTS venue_field_provenance (
  id            BIGSERIAL   PRIMARY KEY,
  venue_id      UUID        NOT NULL REFERENCES venues(id) ON DELETE CASCADE,
  event_year    INT,                                    -- NULL for catalog fields
  field_name    TEXT        NOT NULL,                   -- e.g. 'submission_deadline', 'issn'
  source        TEXT        NOT NULL,                   -- e.g. 'ccf_deadlines', 'openalex'
  confidence    FLOAT       NOT NULL DEFAULT 0.0
                            CHECK (confidence >= 0.0 AND confidence <= 1.0),
  parsed_value  TEXT,                                   -- the value as applied to the row
  raw_snapshot_id BIGINT    REFERENCES venue_raw_snapshots(id) ON DELETE SET NULL,
  observed_at   TIMESTAMPTZ NOT NULL DEFAULT now(),     -- when the source reported it
  applied_at    TIMESTAMPTZ NOT NULL DEFAULT now(),     -- when we committed it
  expires_at    TIMESTAMPTZ                             -- optional freshness horizon
);

-- One provenance row per (venue, year-or-catalog, field). Expression index
-- collapses NULL event_year to -1 so catalog fields are uniquely keyed.
CREATE UNIQUE INDEX IF NOT EXISTS uq_vfp_field
  ON venue_field_provenance (venue_id, COALESCE(event_year, -1), field_name);
CREATE INDEX IF NOT EXISTS idx_vfp_venue      ON venue_field_provenance(venue_id);
CREATE INDEX IF NOT EXISTS idx_vfp_field      ON venue_field_provenance(field_name);
CREATE INDEX IF NOT EXISTS idx_vfp_applied_at ON venue_field_provenance(applied_at DESC);

ALTER TABLE venue_field_provenance ENABLE ROW LEVEL SECURITY;
DO $$ BEGIN
  CREATE POLICY "vfp_public_read" ON venue_field_provenance FOR SELECT USING (true);
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

-- Staleness as a VIEW over provenance (no separate table). A field is stale
-- when its freshness horizon has passed, or when it has not been re-applied
-- within the per-field-type window.
CREATE OR REPLACE VIEW venue_field_staleness AS
SELECT
  vfp.venue_id,
  vfp.event_year,
  vfp.field_name,
  vfp.source,
  vfp.confidence,
  vfp.applied_at,
  vfp.expires_at,
  (
    (vfp.expires_at IS NOT NULL AND vfp.expires_at < now())
    OR vfp.applied_at < now() - INTERVAL '60 days'
  ) AS is_stale
FROM venue_field_provenance vfp;

-- ─── 4. venue_data_quarantine ─────────────────────────────────────────────────
-- Proposed field changes that did not pass auto-apply (low confidence,
-- anomaly, or unverified venue). Nothing here touches production until a human
-- approves it. venue_id is nullable for records that could not be matched.
CREATE TABLE IF NOT EXISTS venue_data_quarantine (
  id              BIGSERIAL   PRIMARY KEY,
  venue_id        UUID        REFERENCES venues(id) ON DELETE CASCADE,
  event_year      INT,
  field_name      TEXT        NOT NULL,
  proposed_value  TEXT,
  current_value   TEXT,
  source          TEXT        NOT NULL,
  confidence      FLOAT       NOT NULL DEFAULT 0.0
                              CHECK (confidence >= 0.0 AND confidence <= 1.0),
  reason          TEXT        NOT NULL,                 -- why it was quarantined
  status          TEXT        NOT NULL DEFAULT 'pending'
                              CHECK (status IN ('pending', 'approved', 'rejected')),
  sync_run_id     BIGINT      REFERENCES sync_runs(id) ON DELETE SET NULL,
  raw_snapshot_id BIGINT      REFERENCES venue_raw_snapshots(id) ON DELETE SET NULL,
  reviewed_by     TEXT,
  reviewed_at     TIMESTAMPTZ,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_vdq_status     ON venue_data_quarantine(status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_vdq_venue      ON venue_data_quarantine(venue_id);
CREATE INDEX IF NOT EXISTS idx_vdq_sync_run   ON venue_data_quarantine(sync_run_id);
-- At most one pending quarantine row per (venue, year-or-catalog, field).
CREATE UNIQUE INDEX IF NOT EXISTS uq_vdq_pending
  ON venue_data_quarantine (venue_id, COALESCE(event_year, -1), field_name)
  WHERE status = 'pending';

ALTER TABLE venue_data_quarantine ENABLE ROW LEVEL SECURITY;
DO $$ BEGIN
  CREATE POLICY "vdq_public_read" ON venue_data_quarantine FOR SELECT USING (true);
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

-- ─── 5. venue_anchor_proposals ────────────────────────────────────────────────
-- Output of the Anchor Pass running in proposal mode. Candidate external IDs
-- are written here, NOT directly onto venues. A human approves a proposal,
-- which then writes the anchor to venues and flips identity_status to verified.
CREATE TABLE IF NOT EXISTS venue_anchor_proposals (
  id               BIGSERIAL   PRIMARY KEY,
  venue_id         UUID        NOT NULL REFERENCES venues(id) ON DELETE CASCADE,
  external_id_type TEXT        NOT NULL                 -- 'openalex' | 'dblp' | 'issn'
                               CHECK (external_id_type IN ('openalex', 'dblp', 'issn')),
  external_id      TEXT        NOT NULL,
  match_confidence FLOAT       NOT NULL DEFAULT 0.0
                               CHECK (match_confidence >= 0.0 AND match_confidence <= 1.0),
  proposal_status  TEXT        NOT NULL DEFAULT 'manual_review'
                               CHECK (proposal_status IN ('proposed_verified', 'manual_review', 'unanchored')),
  evidence         JSONB       NOT NULL DEFAULT '{}'::jsonb,  -- matched name, scores, etc.
  raw_snapshot_id  BIGINT      REFERENCES venue_raw_snapshots(id) ON DELETE SET NULL,
  sync_run_id      BIGINT      REFERENCES sync_runs(id) ON DELETE SET NULL,
  reviewed_by      TEXT,
  reviewed_at      TIMESTAMPTZ,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- One live proposal per (venue, external id type).
CREATE UNIQUE INDEX IF NOT EXISTS uq_vap_venue_type
  ON venue_anchor_proposals (venue_id, external_id_type);
CREATE INDEX IF NOT EXISTS idx_vap_status ON venue_anchor_proposals(proposal_status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_vap_extid  ON venue_anchor_proposals(external_id_type, external_id);

ALTER TABLE venue_anchor_proposals ENABLE ROW LEVEL SECURITY;
DO $$ BEGIN
  CREATE POLICY "vap_public_read" ON venue_anchor_proposals FOR SELECT USING (true);
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

-- ─── 6. venues.identity_status ────────────────────────────────────────────────
-- A venue is auto-syncable only once an anchor proposal has been approved.
ALTER TABLE venues
  ADD COLUMN IF NOT EXISTS identity_status TEXT NOT NULL DEFAULT 'unverified';

DO $$ BEGIN
  ALTER TABLE venues
    ADD CONSTRAINT venues_identity_status_check
    CHECK (identity_status IN ('verified', 'unverified'));
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

CREATE INDEX IF NOT EXISTS idx_venues_identity_status ON venues(identity_status);

-- ─── 7. Anchor uniqueness guards ──────────────────────────────────────────────
-- One approved external id must point to at most one venue. Existing data may
-- contain duplicate/wrong anchors written by the legacy enrichment script, so
-- a hard unique index could fail to apply. Create the guards only when the
-- column is currently free of duplicates; otherwise emit a NOTICE so the
-- operator can clean duplicates (or let the Anchor Pass re-resolve them) first.
DO $$
DECLARE
  dup_count INT;
BEGIN
  -- openalex_id
  SELECT COUNT(*) INTO dup_count FROM (
    SELECT openalex_id FROM venues
    WHERE openalex_id IS NOT NULL AND openalex_id <> ''
    GROUP BY openalex_id HAVING COUNT(*) > 1
  ) d;
  IF dup_count = 0 THEN
    CREATE UNIQUE INDEX IF NOT EXISTS uq_venues_openalex_id
      ON venues(openalex_id) WHERE openalex_id IS NOT NULL AND openalex_id <> '';
  ELSE
    RAISE NOTICE 'Skipping unique index on venues.openalex_id: % duplicate value(s) present. Clean before enforcing.', dup_count;
  END IF;

  -- dblp_key
  SELECT COUNT(*) INTO dup_count FROM (
    SELECT dblp_key FROM venues
    WHERE dblp_key IS NOT NULL AND dblp_key <> ''
    GROUP BY dblp_key HAVING COUNT(*) > 1
  ) d;
  IF dup_count = 0 THEN
    CREATE UNIQUE INDEX IF NOT EXISTS uq_venues_dblp_key
      ON venues(dblp_key) WHERE dblp_key IS NOT NULL AND dblp_key <> '';
  ELSE
    RAISE NOTICE 'Skipping unique index on venues.dblp_key: % duplicate value(s) present. Clean before enforcing.', dup_count;
  END IF;

  -- issn
  SELECT COUNT(*) INTO dup_count FROM (
    SELECT issn FROM venues
    WHERE issn IS NOT NULL AND issn <> ''
    GROUP BY issn HAVING COUNT(*) > 1
  ) d;
  IF dup_count = 0 THEN
    CREATE UNIQUE INDEX IF NOT EXISTS uq_venues_issn
      ON venues(issn) WHERE issn IS NOT NULL AND issn <> '';
  ELSE
    RAISE NOTICE 'Skipping unique index on venues.issn: % duplicate value(s) present. Clean before enforcing.', dup_count;
  END IF;
END $$;

-- Non-unique lookup indexes are always safe and speed up anchor matching.
CREATE INDEX IF NOT EXISTS idx_venues_openalex_lookup ON venues(openalex_id) WHERE openalex_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_venues_dblp_lookup     ON venues(dblp_key)    WHERE dblp_key    IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_venues_issn_lookup     ON venues(issn)        WHERE issn        IS NOT NULL;
