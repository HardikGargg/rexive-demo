-- ===================================================================
-- 011_fix_venue_key_constraint.sql
-- Fix: PostgREST rejects partial unique indexes as ON CONFLICT targets,
-- which broke `scripts/import_venue_catalog.py` (error code 42P10).
--
-- Replace the partial unique INDEX created in 009 with a real
-- UNIQUE CONSTRAINT. NULL values are still allowed (NULL ≠ NULL in
-- Postgres unique constraints), so legacy rows without venue_key are fine.
-- ===================================================================

DROP INDEX IF EXISTS idx_venues_venue_key;

DO $$ BEGIN
  ALTER TABLE venues ADD CONSTRAINT venues_venue_key_key UNIQUE (venue_key);
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;
