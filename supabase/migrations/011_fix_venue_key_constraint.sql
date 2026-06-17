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

-- Add the UNIQUE constraint only if it is not already present. 009 may have
-- already created `venues_venue_key_key`; adding it again raises duplicate_table
-- (42P07, "relation already exists") rather than duplicate_object, so we guard
-- on the catalog instead of relying on a single EXCEPTION class.
DO $$ BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint WHERE conname = 'venues_venue_key_key'
  ) THEN
    ALTER TABLE venues ADD CONSTRAINT venues_venue_key_key UNIQUE (venue_key);
  END IF;
EXCEPTION WHEN duplicate_object OR duplicate_table THEN NULL;
END $$;
