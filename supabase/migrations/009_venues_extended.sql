-- ===================================================================
-- 009_venues_extended.sql
-- Bring the Supabase venues table up to parity with data/venues/catalog.csv:
--   1. Add catalog provenance columns (venue_key, domain, subfield, etc.)
--   2. Add venue_aliases table (mirrors data/venues/aliases.csv)
--   3. Expand research_area taxonomy to all 14 domain slugs
-- Run AFTER 008_post_import_indexes.sql.
-- Idempotent.
-- ===================================================================

-- ─── 1. Extend venues with catalog metadata ────────────────────────────────────
ALTER TABLE venues
  ADD COLUMN IF NOT EXISTS venue_key        TEXT,
  ADD COLUMN IF NOT EXISTS domain           TEXT,
  ADD COLUMN IF NOT EXISTS subfield         TEXT,
  ADD COLUMN IF NOT EXISTS rank_source      TEXT,
  ADD COLUMN IF NOT EXISTS issn             TEXT,
  ADD COLUMN IF NOT EXISTS country_scope    TEXT,
  ADD COLUMN IF NOT EXISTS submission_model TEXT,
  ADD COLUMN IF NOT EXISTS source           TEXT,
  ADD COLUMN IF NOT EXISTS source_quality   TEXT,
  ADD COLUMN IF NOT EXISTS notes            TEXT,
  ADD COLUMN IF NOT EXISTS catalog_imported_at TIMESTAMPTZ;

-- Use a real UNIQUE CONSTRAINT (not a partial index) so PostgREST accepts it
-- as a valid ON CONFLICT target. Multiple NULL venue_keys are still allowed.
DO $$ BEGIN
  ALTER TABLE venues ADD CONSTRAINT venues_venue_key_key UNIQUE (venue_key);
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

CREATE INDEX IF NOT EXISTS idx_venues_domain   ON venues(domain);
CREATE INDEX IF NOT EXISTS idx_venues_subfield ON venues(subfield);

-- ─── 2. venue_aliases table (search aliases from data/venues/aliases.csv) ──────
CREATE TABLE IF NOT EXISTS venue_aliases (
  id                BIGSERIAL   PRIMARY KEY,
  venue_id          UUID        NOT NULL REFERENCES venues(id) ON DELETE CASCADE,
  alias             TEXT        NOT NULL,
  normalized_alias  TEXT        NOT NULL,
  created_at        TIMESTAMPTZ DEFAULT now(),
  UNIQUE (venue_id, normalized_alias)
);

CREATE INDEX IF NOT EXISTS idx_venue_aliases_norm ON venue_aliases(normalized_alias);
CREATE INDEX IF NOT EXISTS idx_venue_aliases_venue ON venue_aliases(venue_id);

ALTER TABLE venue_aliases ENABLE ROW LEVEL SECURITY;
CREATE POLICY "venue_aliases_public_read" ON venue_aliases FOR SELECT USING (true);

-- ─── 3. Expand research_area to all 14 domain slugs ────────────────────────────
INSERT INTO research_area (slug, label, sort_order) VALUES
  ('medicine',             'Medicine & Health Sciences',       20),
  ('life_sciences',        'Life Sciences & Biology',          21),
  ('physical_sciences',    'Physical Sciences & Mathematics',  22),
  ('engineering',          'Engineering & Technology',         23),
  ('computer_science',     'Computer Science (General)',       24),
  ('business_economics',   'Business & Economics',             25),
  ('management_logistics', 'Management & Logistics',           26),
  ('social_sciences',      'Social Sciences',                  27),
  ('humanities_arts',      'Humanities & Arts',                28),
  ('law',                  'Law & Legal Studies',              29),
  ('environmental_earth',  'Environmental & Earth Sciences',   30),
  ('agriculture_food',     'Agriculture & Food Sciences',      31),
  ('education',            'Education',                        32),
  ('multidisciplinary',    'Multidisciplinary',                33)
ON CONFLICT (slug) DO NOTHING;
