-- ===================================================================
-- 005_notifications_reminders.sql
-- Deadline reminder jobs table + venue follow notifications trigger
-- ===================================================================

-- ─── reminder_jobs ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS reminder_jobs (
  id           SERIAL      PRIMARY KEY,
  user_id      INT         REFERENCES users(user_id) ON DELETE CASCADE,
  item_type    TEXT        NOT NULL,  -- 'fellowship' | 'venue'
  item_id      TEXT        NOT NULL,
  remind_at    TIMESTAMPTZ NOT NULL,
  sent         BOOLEAN     DEFAULT false,
  created_at   TIMESTAMPTZ DEFAULT now()
);

ALTER TABLE reminder_jobs ENABLE ROW LEVEL SECURITY;
CREATE POLICY "reminder_jobs_self" ON reminder_jobs FOR ALL USING (true);

CREATE INDEX IF NOT EXISTS idx_reminder_jobs_due ON reminder_jobs(remind_at) WHERE sent = false;

-- ─── Auto-create reminders when fellowship is followed ────────────────────────
CREATE OR REPLACE FUNCTION create_fellowship_reminders()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
DECLARE
  f_deadline DATE;
  f_rolling  BOOLEAN;
BEGIN
  SELECT deadline, rolling_deadline INTO f_deadline, f_rolling
  FROM fellowships WHERE id = NEW.fellowship_id;

  -- Only schedule for non-rolling with a future deadline
  IF f_rolling = false AND f_deadline IS NOT NULL AND f_deadline > CURRENT_DATE THEN
    -- 7-day reminder
    IF f_deadline - 7 > CURRENT_DATE THEN
      INSERT INTO reminder_jobs (user_id, item_type, item_id, remind_at)
      VALUES (NEW.user_id, 'fellowship', NEW.fellowship_id, (f_deadline - 7)::TIMESTAMPTZ);
    END IF;
    -- 3-day reminder
    IF f_deadline - 3 > CURRENT_DATE THEN
      INSERT INTO reminder_jobs (user_id, item_type, item_id, remind_at)
      VALUES (NEW.user_id, 'fellowship', NEW.fellowship_id, (f_deadline - 3)::TIMESTAMPTZ);
    END IF;
    -- 1-day reminder
    IF f_deadline - 1 >= CURRENT_DATE THEN
      INSERT INTO reminder_jobs (user_id, item_type, item_id, remind_at)
      VALUES (NEW.user_id, 'fellowship', NEW.fellowship_id, (f_deadline - 1)::TIMESTAMPTZ);
    END IF;
  END IF;
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS fellowship_follow_reminders ON user_fellowship_follows;
CREATE TRIGGER fellowship_follow_reminders
  AFTER INSERT ON user_fellowship_follows
  FOR EACH ROW EXECUTE FUNCTION create_fellowship_reminders();

-- ─── Clean up reminders when fellowship is unfollowed ─────────────────────────
CREATE OR REPLACE FUNCTION delete_fellowship_reminders()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
  DELETE FROM reminder_jobs
  WHERE user_id = OLD.user_id
    AND item_type = 'fellowship'
    AND item_id = OLD.fellowship_id
    AND sent = false;
  RETURN OLD;
END;
$$;

DROP TRIGGER IF EXISTS fellowship_unfollow_cleanup ON user_fellowship_follows;
CREATE TRIGGER fellowship_unfollow_cleanup
  AFTER DELETE ON user_fellowship_follows
  FOR EACH ROW EXECUTE FUNCTION delete_fellowship_reminders();
