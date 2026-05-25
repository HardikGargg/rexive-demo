-- ===================================================================
-- 002_venues_base.sql
-- Rexive fresh-database base: venues, events, follows, papers.
-- Run AFTER 001_core_users_profile.sql on a NEW Supabase project.
-- ===================================================================

-- ─── venue_type enum ─────────────────────────────────────────────────────────
DO $$ BEGIN
  CREATE TYPE venue_type AS ENUM ('conference', 'journal');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

-- ─── venues ──────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS venues (
  id          UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
  type        venue_type  NOT NULL,
  acronym     TEXT        NOT NULL,
  full_name   TEXT        NOT NULL,
  core_rank   TEXT,
  h_index     INT,
  field       TEXT,
  website     TEXT,
  created_at  TIMESTAMPTZ DEFAULT now()
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_venues_acronym ON venues(acronym);

ALTER TABLE venues ENABLE ROW LEVEL SECURITY;
CREATE POLICY "venues_public_read" ON venues FOR SELECT USING (true);

-- ─── venue_events ──────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS venue_events (
  id                  UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
  venue_id            UUID        NOT NULL REFERENCES venues(id) ON DELETE CASCADE,
  year                INT         NOT NULL,
  submission_deadline TIMESTAMPTZ,
  notification_date   TIMESTAMPTZ,
  conference_date     TIMESTAMPTZ,
  location            TEXT,
  created_at          TIMESTAMPTZ DEFAULT now(),
  UNIQUE (venue_id, year)
);

CREATE INDEX IF NOT EXISTS idx_venue_events_venue ON venue_events(venue_id);

ALTER TABLE venue_events ENABLE ROW LEVEL SECURITY;
CREATE POLICY "venue_events_public_read" ON venue_events FOR SELECT USING (true);

-- ─── user_follows ──────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS user_follows (
  id         UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id    INT         NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
  venue_id   UUID        NOT NULL REFERENCES venues(id) ON DELETE CASCADE,
  created_at TIMESTAMPTZ DEFAULT now(),
  UNIQUE (user_id, venue_id)
);

CREATE INDEX IF NOT EXISTS idx_user_follows_user  ON user_follows(user_id);
CREATE INDEX IF NOT EXISTS idx_user_follows_venue ON user_follows(venue_id);

ALTER TABLE user_follows ENABLE ROW LEVEL SECURITY;
CREATE POLICY "user_follows_read"   ON user_follows FOR SELECT USING (true);
CREATE POLICY "user_follows_insert" ON user_follows FOR INSERT WITH CHECK (true);
CREATE POLICY "user_follows_delete" ON user_follows FOR DELETE USING (true);

-- ─── paper (minimal — venue proceedings only) ──────────────────────────────────
CREATE SEQUENCE IF NOT EXISTS paper_paper_id_seq AS INT START 1;

CREATE TABLE IF NOT EXISTS paper (
  paper_id        INT         PRIMARY KEY DEFAULT nextval('paper_paper_id_seq'),
  title           VARCHAR(500) NOT NULL,
  abstract        TEXT,
  category        VARCHAR,
  pdf_link        TEXT,
  doi_link        VARCHAR(255),
  citation_count  INT         DEFAULT 0,
  publication_date DATE,
  created_at      TIMESTAMPTZ DEFAULT now(),
  video_url       TEXT,
  image_urls      TEXT[]
);

ALTER TABLE paper ENABLE ROW LEVEL SECURITY;
CREATE POLICY "paper_public_read" ON paper FOR SELECT USING (true);

-- ─── paper_venue ───────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS paper_venue (
  paper_id  INT  NOT NULL REFERENCES paper(paper_id) ON DELETE CASCADE,
  venue_id  UUID NOT NULL REFERENCES venues(id) ON DELETE CASCADE,
  PRIMARY KEY (paper_id, venue_id)
);

CREATE INDEX IF NOT EXISTS idx_paper_venue_paper ON paper_venue(paper_id);
CREATE INDEX IF NOT EXISTS idx_paper_venue_venue ON paper_venue(venue_id);

ALTER TABLE paper_venue ENABLE ROW LEVEL SECURITY;
CREATE POLICY "paper_venue_public_read" ON paper_venue FOR SELECT USING (true);

-- ─── Notify venue followers when new paper is linked ───────────────────────────
CREATE OR REPLACE FUNCTION notify_venue_followers()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
DECLARE
  v_acronym TEXT;
  p_title   TEXT;
  follower  RECORD;
BEGIN
  SELECT acronym INTO v_acronym FROM venues WHERE id = NEW.venue_id;
  SELECT title   INTO p_title   FROM paper   WHERE paper_id = NEW.paper_id;

  FOR follower IN
    SELECT user_id FROM user_follows WHERE venue_id = NEW.venue_id
  LOOP
    INSERT INTO notification (user_id, type, message)
    VALUES (
      follower.user_id,
      'VenueUpdate',
      'New paper in ' || COALESCE(v_acronym, 'venue') || ': "' ||
        LEFT(COALESCE(p_title, 'Untitled'), 60) ||
        CASE WHEN LENGTH(COALESCE(p_title, '')) > 60 THEN '…' ELSE '' END || '"'
    );
  END LOOP;

  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_venue_paper_notify ON paper_venue;
CREATE TRIGGER trg_venue_paper_notify
  AFTER INSERT ON paper_venue
  FOR EACH ROW EXECUTE FUNCTION notify_venue_followers();
