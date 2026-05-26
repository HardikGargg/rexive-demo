-- ===================================================================
-- 012_match_discovery_threshold.sql
-- Improve match_discovery RPC:
--   1. Add match_threshold param to filter low-similarity noise
--   2. Pull next upcoming submission_deadline for venue items
-- ===================================================================

CREATE OR REPLACE FUNCTION match_discovery(
  query_embedding  vector(384),
  match_count      INT     DEFAULT 20,
  match_threshold  FLOAT   DEFAULT 0.10
)
RETURNS TABLE (
  item_type   TEXT,
  item_id     TEXT,
  title       TEXT,
  subtitle    TEXT,
  similarity  FLOAT,
  deadline    DATE,
  url         TEXT,
  meta        JSONB
)
LANGUAGE plpgsql STABLE AS $$
BEGIN
  RETURN QUERY

  -- ─── Fellowships ─────────────────────────────────────────────────
  SELECT
    'fellowship'::TEXT                               AS item_type,
    f.id::TEXT                                       AS item_id,
    f.name                                           AS title,
    COALESCE(f.funder, '')                           AS subtitle,
    1 - (f.embedding <=> query_embedding)            AS similarity,
    f.deadline                                       AS deadline,
    COALESCE(f.website, '')                          AS url,
    jsonb_build_object(
      'category', f.category,
      'country',  f.country,
      'amount',   f.amount,
      'domain',   f.domain
    )                                                AS meta
  FROM fellowships f
  WHERE f.embedding IS NOT NULL
    AND 1 - (f.embedding <=> query_embedding) > match_threshold

  UNION ALL

  -- ─── Conferences ─────────────────────────────────────────────────
  SELECT
    'venue_conference'::TEXT                         AS item_type,
    v.id::TEXT                                       AS item_id,
    v.acronym                                        AS title,
    COALESCE(v.full_name, '')                        AS subtitle,
    1 - (v.embedding <=> query_embedding)            AS similarity,
    ve.submission_deadline                           AS deadline,
    COALESCE(v.website, '')                          AS url,
    jsonb_build_object(
      'tier',   v.core_rank,
      'field',  v.field,
      'domain', v.domain
    )                                                AS meta
  FROM venues v
  LEFT JOIN LATERAL (
    SELECT submission_deadline
    FROM venue_events
    WHERE venue_id = v.id
      AND submission_deadline >= CURRENT_DATE
    ORDER BY submission_deadline
    LIMIT 1
  ) ve ON true
  WHERE v.embedding IS NOT NULL
    AND v.type = 'conference'
    AND 1 - (v.embedding <=> query_embedding) > match_threshold

  UNION ALL

  -- ─── Journals ────────────────────────────────────────────────────
  SELECT
    'venue_journal'::TEXT                            AS item_type,
    v.id::TEXT                                       AS item_id,
    v.acronym                                        AS title,
    COALESCE(v.full_name, '')                        AS subtitle,
    1 - (v.embedding <=> query_embedding)            AS similarity,
    NULL::DATE                                       AS deadline,
    COALESCE(v.website, '')                          AS url,
    jsonb_build_object(
      'tier',   v.core_rank,
      'field',  v.field,
      'domain', v.domain
    )                                                AS meta
  FROM venues v
  WHERE v.embedding IS NOT NULL
    AND v.type = 'journal'
    AND 1 - (v.embedding <=> query_embedding) > match_threshold

  ORDER BY similarity DESC
  LIMIT match_count;
END;
$$;
