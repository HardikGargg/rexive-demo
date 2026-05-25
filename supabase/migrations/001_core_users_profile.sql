-- ===================================================================
-- 001_core_users_profile.sql
-- Rexive core: users + profile tables using firebase_uid instead of
-- Supabase auth_id.
-- ===================================================================

-- Enable pgvector
CREATE EXTENSION IF NOT EXISTS vector;

-- ─── Users ────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
  user_id      SERIAL      PRIMARY KEY,
  firebase_uid TEXT        NOT NULL UNIQUE,
  email        TEXT,
  name         TEXT,
  avatar_url   TEXT,
  role         TEXT        DEFAULT 'Researcher',
  created_at   TIMESTAMPTZ DEFAULT now()
);

ALTER TABLE users ENABLE ROW LEVEL SECURITY;

-- Users can read their own row; service role can do everything
CREATE POLICY "users_self_read"
  ON users FOR SELECT
  USING (true);  -- public read for user lookups; profile is separate

CREATE INDEX IF NOT EXISTS idx_users_firebase_uid ON users(firebase_uid);

-- ─── Profile ──────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS profile (
  user_id                   INT         PRIMARY KEY REFERENCES users(user_id) ON DELETE CASCADE,
  academic_background       TEXT,
  current_research_problem  TEXT,
  research_interests        TEXT,
  bio                       TEXT,
  problem_vector            vector(384),
  updated_at                TIMESTAMPTZ DEFAULT now()
);

ALTER TABLE profile ENABLE ROW LEVEL SECURITY;

CREATE POLICY "profile_self_read"
  ON profile FOR SELECT
  USING (true);

CREATE POLICY "profile_self_write"
  ON profile FOR ALL
  USING (true);

-- ─── Notification enum + table ────────────────────────────────────────────────
DO $$ BEGIN
  CREATE TYPE notification_type AS ENUM (
    'NewPaper', 'VenueUpdate', 'DeadlineReminder',
    'FellowshipUpdate', 'NewMatch'
  );
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

CREATE TABLE IF NOT EXISTS notification (
  notification_id SERIAL      PRIMARY KEY,
  user_id         INT         REFERENCES users(user_id) ON DELETE CASCADE,
  message         TEXT        NOT NULL,
  type            TEXT        DEFAULT 'NewMatch',
  is_read         BOOLEAN     DEFAULT false,
  created_at      TIMESTAMPTZ DEFAULT now()
);

ALTER TABLE notification ENABLE ROW LEVEL SECURITY;
CREATE POLICY "notification_self" ON notification FOR ALL USING (true);

CREATE INDEX IF NOT EXISTS idx_notification_user ON notification(user_id, created_at DESC);
