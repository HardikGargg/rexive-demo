-- ===================================================================
-- 008_post_import_indexes.sql
-- Run AFTER importing fellowships.csv (needs ~100+ rows for ivfflat).
-- Also safe to re-run after venue embedding backfill.
-- ===================================================================

CREATE INDEX IF NOT EXISTS idx_fellowships_embedding
  ON fellowships USING ivfflat (embedding vector_cosine_ops)
  WITH (lists = 100);

CREATE INDEX IF NOT EXISTS idx_venues_embedding
  ON venues USING ivfflat (embedding vector_cosine_ops)
  WITH (lists = 50);
