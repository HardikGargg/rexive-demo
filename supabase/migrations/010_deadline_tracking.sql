-- ===================================================================
-- 010_deadline_tracking.sql
-- Multi-source deadline refresh infrastructure:
--   1. venue_deadline_sources  – raw payload per (venue, source)
--   2. venue_updates_log       – field-level change history
--   3. Trigger: schedule reminders + log updates whenever venue_events
--      submission_deadline changes for any venue with followers
-- Run AFTER 009_venues_extended.sql.
-- Idempotent.
-- ===================================================================

-- ─── 1. venue_deadline_sources ────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS venue_deadline_sources (
  venue_id    UUID        NOT NULL REFERENCES venues(id) ON DELETE CASCADE,
  source      TEXT        NOT NULL,
  raw_data    JSONB,
  fetched_at  TIMESTAMPTZ DEFAULT now(),
  http_status INT,
  error       TEXT,
  PRIMARY KEY (venue_id, source)
);

CREATE INDEX IF NOT EXISTS idx_vds_fetched_at ON venue_deadline_sources(fetched_at DESC);

ALTER TABLE venue_deadline_sources ENABLE ROW LEVEL SECURITY;
CREATE POLICY "vds_service_only" ON venue_deadline_sources FOR SELECT USING (true);

-- ─── 2. venue_updates_log ─────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS venue_updates_log (
  id         BIGSERIAL   PRIMARY KEY,
  venue_id   UUID        NOT NULL REFERENCES venues(id) ON DELETE CASCADE,
  field      TEXT        NOT NULL,
  old_value  TEXT,
  new_value  TEXT,
  source     TEXT,
  year       INT,
  logged_at  TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_vul_venue       ON venue_updates_log(venue_id, logged_at DESC);
CREATE INDEX IF NOT EXISTS idx_vul_logged_at   ON venue_updates_log(logged_at DESC);

ALTER TABLE venue_updates_log ENABLE ROW LEVEL SECURITY;
CREATE POLICY "vul_public_read" ON venue_updates_log FOR SELECT USING (true);

-- ─── 3. Helper: has the venue any followers? ───────────────────────────────────
CREATE OR REPLACE FUNCTION venue_has_followers(p_venue_id UUID)
RETURNS BOOLEAN LANGUAGE sql STABLE AS $$
  SELECT EXISTS (SELECT 1 FROM user_follows WHERE venue_id = p_venue_id);
$$;

-- ─── 4. Trigger: log + notify when venue_events deadline changes ──────────────
CREATE OR REPLACE FUNCTION on_venue_event_change()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
DECLARE
  v_acronym TEXT;
  follower  RECORD;
  old_dl    TIMESTAMPTZ;
  new_dl    TIMESTAMPTZ;
  changed   BOOLEAN := FALSE;
  msg       TEXT;
BEGIN
  IF TG_OP = 'INSERT' THEN
    old_dl := NULL;
    new_dl := NEW.submission_deadline;
    changed := new_dl IS NOT NULL;
  ELSE
    old_dl := OLD.submission_deadline;
    new_dl := NEW.submission_deadline;
    changed := old_dl IS DISTINCT FROM new_dl;
  END IF;

  IF NOT changed THEN
    RETURN NEW;
  END IF;

  INSERT INTO venue_updates_log (venue_id, field, old_value, new_value, source, year)
  VALUES (NEW.venue_id,
          'submission_deadline',
          old_dl::TEXT,
          new_dl::TEXT,
          COALESCE(current_setting('rexive.refresh_source', true), 'manual'),
          NEW.year);

  -- Notify followers (only meaningful when deadline becomes set or changes)
  SELECT acronym INTO v_acronym FROM venues WHERE id = NEW.venue_id;

  FOR follower IN
    SELECT user_id FROM user_follows WHERE venue_id = NEW.venue_id
  LOOP
    IF old_dl IS NULL AND new_dl IS NOT NULL THEN
      msg := 'New ' || COALESCE(v_acronym, 'venue') || ' ' || NEW.year ||
             ' deadline: ' || TO_CHAR(new_dl, 'Mon DD, YYYY');
    ELSIF new_dl IS NULL THEN
      msg := COALESCE(v_acronym, 'venue') || ' ' || NEW.year || ' deadline removed.';
    ELSE
      msg := COALESCE(v_acronym, 'venue') || ' ' || NEW.year || ' deadline updated to ' ||
             TO_CHAR(new_dl, 'Mon DD, YYYY');
    END IF;

    INSERT INTO notification (user_id, type, message)
    VALUES (follower.user_id, 'VenueUpdate', msg);

    -- Schedule 7/3/1 day reminders (only future ones)
    IF new_dl IS NOT NULL AND new_dl > NOW() THEN
      -- Clean any prior pending reminders for this user/venue
      DELETE FROM reminder_jobs
       WHERE user_id   = follower.user_id
         AND item_type = 'venue'
         AND item_id   = NEW.venue_id::TEXT
         AND sent      = FALSE;

      IF new_dl - INTERVAL '7 days' > NOW() THEN
        INSERT INTO reminder_jobs (user_id, item_type, item_id, remind_at)
        VALUES (follower.user_id, 'venue', NEW.venue_id::TEXT, new_dl - INTERVAL '7 days');
      END IF;
      IF new_dl - INTERVAL '3 days' > NOW() THEN
        INSERT INTO reminder_jobs (user_id, item_type, item_id, remind_at)
        VALUES (follower.user_id, 'venue', NEW.venue_id::TEXT, new_dl - INTERVAL '3 days');
      END IF;
      IF new_dl - INTERVAL '1 day' > NOW() THEN
        INSERT INTO reminder_jobs (user_id, item_type, item_id, remind_at)
        VALUES (follower.user_id, 'venue', NEW.venue_id::TEXT, new_dl - INTERVAL '1 day');
      END IF;
    END IF;
  END LOOP;

  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_venue_event_change ON venue_events;
CREATE TRIGGER trg_venue_event_change
  AFTER INSERT OR UPDATE OF submission_deadline, notification_date, conference_date, location
  ON venue_events
  FOR EACH ROW EXECUTE FUNCTION on_venue_event_change();

-- ─── 5. RPC: list_venues_filtered v2 — adds has_deadline_update flag ──────────
-- Adds a flag indicating whether this venue had any logged update in the last
-- 30 days. Drop and recreate so Postgres allows changing the return signature.
DROP FUNCTION IF EXISTS list_venues_filtered(TEXT, TEXT[], TEXT[], TEXT, BOOLEAN, TEXT, INT, INT);

CREATE OR REPLACE FUNCTION list_venues_filtered(
  p_type             TEXT    DEFAULT NULL,
  p_core_tiers       TEXT[]  DEFAULT NULL,
  p_area_slugs       TEXT[]  DEFAULT NULL,
  p_q                TEXT    DEFAULT NULL,
  p_open_submission  BOOLEAN DEFAULT NULL,
  p_sort             TEXT    DEFAULT 'acronym',
  p_limit            INT     DEFAULT 50,
  p_offset           INT     DEFAULT 0
)
RETURNS TABLE (
  id                              UUID,
  type                            venue_type,
  acronym                         TEXT,
  full_name                       TEXT,
  core_rank                       TEXT,
  ccf_tier                        TEXT,
  h_index                         INT,
  field                           TEXT,
  website                         TEXT,
  dblp_key                        TEXT,
  openalex_id                     TEXT,
  accepts_submissions_year_round  BOOLEAN,
  created_at                      TIMESTAMPTZ,
  area_slugs                      TEXT[],
  open_submission                 BOOLEAN,
  next_deadline                   TIMESTAMPTZ,
  next_event_year                 INT,
  next_location                   TEXT,
  notification_date               TIMESTAMPTZ,
  conference_date                 TIMESTAMPTZ,
  has_deadline_update             BOOLEAN,
  last_update_at                  TIMESTAMPTZ
)
LANGUAGE plpgsql STABLE AS $$
BEGIN
  RETURN QUERY
  WITH venue_areas AS (
    SELECT  vra.venue_id,
            ARRAY_AGG(ra.slug ORDER BY ra.sort_order) AS area_slugs
    FROM    venue_research_area vra
    JOIN    research_area ra ON ra.id = vra.area_id
    GROUP   BY vra.venue_id
  ),
  venue_next_event AS (
    SELECT DISTINCT ON (ve.venue_id)
            ve.venue_id,
            ve.submission_deadline  AS next_deadline,
            ve.year                 AS next_event_year,
            ve.location             AS next_location,
            ve.notification_date,
            ve.conference_date
    FROM    venue_events ve
    WHERE   ve.submission_deadline >= NOW()
    ORDER   BY ve.venue_id, ve.submission_deadline ASC
  ),
  venue_open AS (
    SELECT  v2.id AS venue_id,
            (
              COALESCE(v2.accepts_submissions_year_round, FALSE)
              OR EXISTS (
                SELECT 1 FROM venue_events ve2
                WHERE  ve2.venue_id = v2.id AND ve2.submission_deadline >= NOW()
              )
            ) AS open_submission
    FROM    venues v2
  ),
  venue_recent_update AS (
    SELECT  vul.venue_id, MAX(vul.logged_at) AS last_update_at
    FROM    venue_updates_log vul
    WHERE   vul.logged_at >= NOW() - INTERVAL '30 days'
      AND   vul.field IN ('submission_deadline','notification_date','conference_date')
    GROUP   BY vul.venue_id
  )
  SELECT
    v.id, v.type, v.acronym, v.full_name,
    v.core_rank, v.ccf_tier, v.h_index, v.field, v.website,
    v.dblp_key, v.openalex_id,
    COALESCE(v.accepts_submissions_year_round, FALSE),
    v.created_at,
    COALESCE(va.area_slugs, ARRAY[]::TEXT[]),
    COALESCE(vo.open_submission, FALSE),
    vne.next_deadline, vne.next_event_year, vne.next_location,
    vne.notification_date, vne.conference_date,
    (vru.last_update_at IS NOT NULL) AS has_deadline_update,
    vru.last_update_at
  FROM    venues v
  LEFT JOIN venue_areas         va  ON va.venue_id  = v.id
  LEFT JOIN venue_next_event    vne ON vne.venue_id = v.id
  LEFT JOIN venue_open          vo  ON vo.venue_id  = v.id
  LEFT JOIN venue_recent_update vru ON vru.venue_id = v.id
  WHERE
    (p_type IS NULL OR v.type::TEXT = p_type)
    AND (p_core_tiers IS NULL OR v.core_rank = ANY(p_core_tiers))
    AND (
      p_area_slugs IS NULL
      OR EXISTS (
        SELECT 1
        FROM   venue_research_area vra2
        JOIN   research_area ra2 ON ra2.id = vra2.area_id
        WHERE  vra2.venue_id = v.id AND ra2.slug = ANY(p_area_slugs)
      )
    )
    AND (
      p_q IS NULL
      OR v.acronym   ILIKE '%' || p_q || '%'
      OR v.full_name ILIKE '%' || p_q || '%'
      OR v.field     ILIKE '%' || p_q || '%'
      OR EXISTS (
        SELECT 1 FROM venue_aliases va2
        WHERE va2.venue_id = v.id
          AND va2.normalized_alias ILIKE '%' || LOWER(REGEXP_REPLACE(p_q, '\s+', '', 'g')) || '%'
      )
    )
    AND (p_open_submission IS NULL OR p_open_submission = COALESCE(vo.open_submission, FALSE))
  ORDER BY
    CASE WHEN p_sort = 'tier' THEN
      CASE v.core_rank WHEN 'A*' THEN 1 WHEN 'A+' THEN 1 WHEN 'A' THEN 2 WHEN 'B' THEN 3 WHEN 'C' THEN 4 ELSE 5 END
    END ASC NULLS LAST,
    CASE WHEN p_sort = 'deadline_soonest' THEN vne.next_deadline END ASC NULLS LAST,
    CASE WHEN p_sort = 'recently_updated' THEN -EXTRACT(EPOCH FROM vru.last_update_at) END ASC NULLS LAST,
    v.acronym ASC
  LIMIT  p_limit
  OFFSET p_offset;
END;
$$;
