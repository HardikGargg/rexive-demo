-- ===================================================================
-- 015_venue_bootstrap.sql
-- Prepares the venues table for the bootstrap pipeline run:
--   1. deadline_typical_month  – typical submission-deadline month (1–12)
--      stored on the venue so the UI can display "Typically due in <Month>"
--      when no active deadline exists for the current cycle.
--   2. Drop source / source_quality – internal catalog-management columns
--      that have no meaning once venues are tracked by the trust pipeline.
--      The trust substrate (sync_runs, venue_field_provenance, etc.) is the
--      correct place for provenance; these catalogue-origin columns are noise.
--
-- Run AFTER 014_trust_substrate.sql.  Idempotent.
-- ===================================================================

-- ─── 1. deadline_typical_month ────────────────────────────────────────────────
-- NULL  = unknown / not yet computed
-- 1–12  = typical calendar month of the submission deadline
-- Derived from CCF-deadlines historical YAML (confs[].deadline), mode month.
ALTER TABLE venues
  ADD COLUMN IF NOT EXISTS deadline_typical_month INT
    CHECK (deadline_typical_month BETWEEN 1 AND 12);

COMMENT ON COLUMN venues.deadline_typical_month IS
  'Typical submission-deadline month (1=Jan…12=Dec, NULL=unknown). '
  'Populated by bootstrap_all.py from CCF historical data. '
  'Shown in the UI when no live active deadline exists.';

CREATE INDEX IF NOT EXISTS idx_venues_typical_month
  ON venues(deadline_typical_month)
  WHERE deadline_typical_month IS NOT NULL;

-- ─── 2. Drop internal catalog-management columns ──────────────────────────────
-- These were written during the one-shot catalog import to record where each
-- venue entry originally came from ("IIT Indore CSE List", "CCF-Deadlines",
-- source_quality = "curated"/"indexed"). That information is now superseded by
-- the trust substrate (venue_field_provenance, sync_runs).
ALTER TABLE venues
  DROP COLUMN IF EXISTS source_quality,
  DROP COLUMN IF EXISTS source;
