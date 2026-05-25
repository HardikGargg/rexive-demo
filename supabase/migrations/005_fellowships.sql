-- ===================================================================
-- 005_fellowships.sql
-- Fellowships table + user follow table
-- ===================================================================

CREATE TABLE IF NOT EXISTS fellowships (
  id                        TEXT        PRIMARY KEY,
  name                      TEXT        NOT NULL,
  category                  TEXT        CHECK (category IN ('Fellowship','Grant','Travel Grant','Award','Scholarship')),
  ecosystem                 TEXT,
  domain                    TEXT,
  eligibility_type          TEXT,
  funder                    TEXT,
  country                   TEXT,
  amount                    TEXT,
  application_open_date     TEXT,
  application_close_date    TEXT,
  application_window_notes  TEXT,
  deadline                  DATE,
  rolling_deadline          BOOLEAN     DEFAULT false,
  featured                  BOOLEAN     DEFAULT false,
  india_eligible            TEXT,
  description               TEXT,
  website                   TEXT,
  apply_url                 TEXT,
  application_type          TEXT,
  data_source               TEXT,
  date_confidence           TEXT,
  refresh_strategy          TEXT,
  metadata                  JSONB,
  embedding                 vector(384),
  created_at                TIMESTAMPTZ DEFAULT now(),
  updated_at                TIMESTAMPTZ DEFAULT now()
);

ALTER TABLE fellowships ENABLE ROW LEVEL SECURITY;
CREATE POLICY "fellowships_public_read" ON fellowships FOR SELECT USING (true);

CREATE INDEX IF NOT EXISTS idx_fellowships_category   ON fellowships(category);
CREATE INDEX IF NOT EXISTS idx_fellowships_country    ON fellowships(country);
CREATE INDEX IF NOT EXISTS idx_fellowships_deadline   ON fellowships(deadline);
CREATE INDEX IF NOT EXISTS idx_fellowships_featured   ON fellowships(featured) WHERE featured = true;
CREATE INDEX IF NOT EXISTS idx_fellowships_rolling    ON fellowships(rolling_deadline) WHERE rolling_deadline = true;

-- NOTE: ivfflat vector index is created in 008_post_import_indexes.sql
-- after fellowships are imported (requires rows in table).

-- ─── User fellowship follows ─────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS user_fellowship_follows (
  user_id        INT  REFERENCES users(user_id) ON DELETE CASCADE,
  fellowship_id  TEXT REFERENCES fellowships(id) ON DELETE CASCADE,
  created_at     TIMESTAMPTZ DEFAULT now(),
  PRIMARY KEY (user_id, fellowship_id)
);

ALTER TABLE user_fellowship_follows ENABLE ROW LEVEL SECURITY;
CREATE POLICY "fellowship_follows_self" ON user_fellowship_follows FOR ALL USING (true);

-- ─── Updated_at trigger ───────────────────────────────────────────────────────
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS fellowships_updated_at ON fellowships;
CREATE TRIGGER fellowships_updated_at
  BEFORE UPDATE ON fellowships
  FOR EACH ROW EXECUTE FUNCTION update_updated_at();
