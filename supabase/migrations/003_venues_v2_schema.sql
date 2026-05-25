-- ===================================================================
-- 003_venues_v2_schema.sql
-- Venues v2: research area taxonomy, extended paper_venue / venues,
-- vector embedding column, and filtered Postgres RPCs.
--
-- Run AFTER 002_venues_base.sql on a fresh Supabase project.
-- ===================================================================

-- ─────────────────────────────────────────────────────────────────────────────
-- 1. Extend venues table
-- ─────────────────────────────────────────────────────────────────────────────
ALTER TABLE venues
  ADD COLUMN IF NOT EXISTS dblp_key                       TEXT,
  ADD COLUMN IF NOT EXISTS openalex_id                    TEXT,
  ADD COLUMN IF NOT EXISTS accepts_submissions_year_round  BOOLEAN DEFAULT FALSE,
  ADD COLUMN IF NOT EXISTS ccf_tier                       TEXT,   -- A | B | C | N/A
  ADD COLUMN IF NOT EXISTS embedding                      vector(384);

-- ─────────────────────────────────────────────────────────────────────────────
-- 2. Extend paper_venue table
-- ─────────────────────────────────────────────────────────────────────────────
ALTER TABLE paper_venue
  ADD COLUMN IF NOT EXISTS proceedings_year  INT,
  ADD COLUMN IF NOT EXISTS dblp_record_id    TEXT,
  ADD COLUMN IF NOT EXISTS ingestion_source  TEXT DEFAULT 'manual';

CREATE INDEX IF NOT EXISTS idx_pv_venue_year ON paper_venue(venue_id, proceedings_year DESC);

-- ─────────────────────────────────────────────────────────────────────────────
-- 3. research_area table
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS research_area (
  id         SMALLSERIAL PRIMARY KEY,
  slug       TEXT        NOT NULL UNIQUE,
  label      TEXT        NOT NULL,
  sort_order INT         NOT NULL DEFAULT 0
);

ALTER TABLE research_area ENABLE ROW LEVEL SECURITY;
CREATE POLICY "research_area_public_read" ON research_area FOR SELECT USING (true);

-- ─────────────────────────────────────────────────────────────────────────────
-- 4. venue_research_area junction
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS venue_research_area (
  venue_id UUID     NOT NULL REFERENCES venues(id)        ON DELETE CASCADE,
  area_id  SMALLINT NOT NULL REFERENCES research_area(id) ON DELETE CASCADE,
  PRIMARY KEY (venue_id, area_id)
);

ALTER TABLE venue_research_area ENABLE ROW LEVEL SECURITY;
CREATE POLICY "vra_public_read" ON venue_research_area FOR SELECT USING (true);

CREATE INDEX IF NOT EXISTS idx_vra_venue ON venue_research_area(venue_id);
CREATE INDEX IF NOT EXISTS idx_vra_area  ON venue_research_area(area_id);

-- ─────────────────────────────────────────────────────────────────────────────
-- 5. RPC: list_venues_filtered
-- ─────────────────────────────────────────────────────────────────────────────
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
  conference_date                 TIMESTAMPTZ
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
    vne.notification_date, vne.conference_date
  FROM    venues v
  LEFT JOIN venue_areas      va  ON va.venue_id  = v.id
  LEFT JOIN venue_next_event vne ON vne.venue_id = v.id
  LEFT JOIN venue_open       vo  ON vo.venue_id  = v.id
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
    )
    AND (p_open_submission IS NULL OR p_open_submission = COALESCE(vo.open_submission, FALSE))
  ORDER BY
    -- tier sort: negate rank number so A*(1)→ sorts first
    CASE WHEN p_sort = 'tier' THEN
      CASE v.core_rank WHEN 'A*' THEN 1 WHEN 'A' THEN 2 WHEN 'B' THEN 3 WHEN 'C' THEN 4 ELSE 5 END
    END ASC NULLS LAST,
    -- deadline soonest
    CASE WHEN p_sort = 'deadline_soonest' THEN vne.next_deadline END ASC NULLS LAST,
    -- always use acronym as final tiebreaker
    v.acronym ASC
  LIMIT  p_limit
  OFFSET p_offset;
END;
$$;

-- ─────────────────────────────────────────────────────────────────────────────
-- 6. RPC: list_venue_papers
--    Paginated, filtered, sorted papers for a single venue.
--    Uses negate trick for conditional sort direction without dynamic SQL.
-- ─────────────────────────────────────────────────────────────────────────────
CREATE OR REPLACE FUNCTION list_venue_papers(
  p_venue_id         UUID,
  p_year_from        INT  DEFAULT NULL,
  p_year_to          INT  DEFAULT NULL,
  p_proceedings_year INT  DEFAULT NULL,
  p_sort             TEXT DEFAULT 'pub_date_desc',
  p_page             INT  DEFAULT 1,
  p_page_size        INT  DEFAULT 20
)
RETURNS JSON
LANGUAGE plpgsql STABLE AS $$
DECLARE
  v_page_size INT;
  v_offset    INT;
  v_total     BIGINT;
  v_items     JSON;
BEGIN
  v_page_size := LEAST(GREATEST(COALESCE(p_page_size, 20), 1), 50);
  v_offset    := (GREATEST(COALESCE(p_page, 1), 1) - 1) * v_page_size;

  SELECT COUNT(*)
  INTO   v_total
  FROM   paper_venue pv
  JOIN   paper p ON p.paper_id = pv.paper_id
  WHERE  pv.venue_id = p_venue_id
    AND  (p_year_from IS NULL
          OR EXTRACT(YEAR FROM COALESCE(p.publication_date, p.created_at::DATE)) >= p_year_from)
    AND  (p_year_to IS NULL
          OR EXTRACT(YEAR FROM COALESCE(p.publication_date, p.created_at::DATE)) <= p_year_to)
    AND  (p_proceedings_year IS NULL OR pv.proceedings_year = p_proceedings_year);

  SELECT JSON_AGG(sub.item)
  INTO   v_items
  FROM (
    SELECT JSON_BUILD_OBJECT(
      'paper_id',        p.paper_id,
      'title',           p.title,
      'abstract',        p.abstract,
      'category',        p.category,
      'pdf_link',        p.pdf_link,
      'doi_link',        p.doi_link,
      'citation_count',  p.citation_count,
      'publication_date',p.publication_date,
      'created_at',      p.created_at,
      'video_url',       p.video_url,
      'image_urls',      p.image_urls,
      'proceedings_year',pv.proceedings_year,
      'ingestion_source',pv.ingestion_source,
      'pub_year',        EXTRACT(YEAR FROM COALESCE(p.publication_date, p.created_at::DATE))::INT
    ) AS item
    FROM   paper_venue pv
    JOIN   paper p ON p.paper_id = pv.paper_id
    WHERE  pv.venue_id = p_venue_id
      AND  (p_year_from IS NULL
            OR EXTRACT(YEAR FROM COALESCE(p.publication_date, p.created_at::DATE)) >= p_year_from)
      AND  (p_year_to IS NULL
            OR EXTRACT(YEAR FROM COALESCE(p.publication_date, p.created_at::DATE)) <= p_year_to)
      AND  (p_proceedings_year IS NULL OR pv.proceedings_year = p_proceedings_year)
    ORDER BY
      -- negate epoch for DESC sorts so we can always use ASC direction
      CASE WHEN p_sort = 'pub_date_desc'
        THEN -EXTRACT(EPOCH FROM COALESCE(p.publication_date::TIMESTAMPTZ, p.created_at))
      END ASC NULLS LAST,
      CASE WHEN p_sort = 'pub_date_asc'
        THEN  EXTRACT(EPOCH FROM COALESCE(p.publication_date::TIMESTAMPTZ, p.created_at))
      END ASC NULLS LAST,
      CASE WHEN p_sort = 'citations_desc'
        THEN -COALESCE(p.citation_count, 0)::FLOAT
      END ASC NULLS LAST,
      CASE WHEN p_sort = 'created_desc'
        THEN -EXTRACT(EPOCH FROM p.created_at)
      END ASC NULLS LAST,
      p.paper_id DESC
    LIMIT  v_page_size
    OFFSET v_offset
  ) sub;

  RETURN JSON_BUILD_OBJECT(
    'items',     COALESCE(v_items, '[]'::JSON),
    'total',     v_total,
    'page',      COALESCE(p_page, 1),
    'page_size', v_page_size,
    'has_more',  (v_offset + v_page_size) < v_total
  );
END;
$$;

-- ─────────────────────────────────────────────────────────────────────────────
-- 7. RPC: get_venue_paper_years — distinct publication years for a venue
-- ─────────────────────────────────────────────────────────────────────────────
CREATE OR REPLACE FUNCTION get_venue_paper_years(p_venue_id UUID)
RETURNS TABLE(pub_year INT)
LANGUAGE sql STABLE AS $$
  SELECT DISTINCT
    EXTRACT(YEAR FROM COALESCE(p.publication_date, p.created_at::DATE))::INT AS pub_year
  FROM paper_venue pv
  JOIN paper p ON p.paper_id = pv.paper_id
  WHERE pv.venue_id = p_venue_id
  ORDER BY pub_year DESC;
$$;
