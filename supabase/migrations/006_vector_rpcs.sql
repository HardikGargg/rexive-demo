-- ===================================================================
-- 004_vector_rpcs.sql
-- Vector similarity RPCs for personalized discovery
-- ===================================================================

-- ─── match_fellowships ────────────────────────────────────────────────────────
CREATE OR REPLACE FUNCTION match_fellowships(
  query_embedding  vector(384),
  match_count      INT     DEFAULT 12,
  match_threshold  FLOAT   DEFAULT 0.1
)
RETURNS TABLE (
  id             TEXT,
  name           TEXT,
  category       TEXT,
  funder         TEXT,
  country        TEXT,
  deadline       DATE,
  rolling_deadline BOOLEAN,
  website        TEXT,
  description    TEXT,
  similarity     FLOAT
)
LANGUAGE plpgsql STABLE AS $$
BEGIN
  RETURN QUERY
  SELECT
    f.id, f.name, f.category, f.funder, f.country,
    f.deadline, f.rolling_deadline, f.website,
    LEFT(f.description, 300),
    1 - (f.embedding <=> query_embedding) AS similarity
  FROM fellowships f
  WHERE f.embedding IS NOT NULL
    AND 1 - (f.embedding <=> query_embedding) > match_threshold
  ORDER BY similarity DESC
  LIMIT match_count;
END;
$$;

-- ─── match_venues ─────────────────────────────────────────────────────────────
CREATE OR REPLACE FUNCTION match_venues(
  query_embedding  vector(384),
  venue_type       TEXT    DEFAULT NULL,
  match_count      INT     DEFAULT 8,
  match_threshold  FLOAT   DEFAULT 0.1
)
RETURNS TABLE (
  id         UUID,
  type       TEXT,
  acronym    TEXT,
  full_name  TEXT,
  field      TEXT,
  core_rank  TEXT,
  website    TEXT,
  similarity FLOAT
)
LANGUAGE plpgsql STABLE AS $$
BEGIN
  RETURN QUERY
  SELECT
    v.id, v.type::TEXT, v.acronym, v.full_name, v.field, v.core_rank, v.website,
    1 - (v.embedding <=> query_embedding) AS similarity
  FROM venues v
  WHERE v.embedding IS NOT NULL
    AND 1 - (v.embedding <=> query_embedding) > match_threshold
    AND (venue_type IS NULL OR v.type::TEXT = venue_type)
  ORDER BY similarity DESC
  LIMIT match_count;
END;
$$;

-- ─── match_discovery — unified homepage feed ──────────────────────────────────
CREATE OR REPLACE FUNCTION match_discovery(
  query_embedding  vector(384),
  match_count      INT     DEFAULT 20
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
  -- Fellowships
  SELECT
    'fellowship'::TEXT                               AS item_type,
    f.id::TEXT                                       AS item_id,
    f.name                                           AS title,
    COALESCE(f.funder, '')                           AS subtitle,
    1 - (f.embedding <=> query_embedding)            AS similarity,
    f.deadline                                       AS deadline,
    COALESCE(f.website, '')                          AS url,
    jsonb_build_object('category', f.category,
                       'country',  f.country,
                       'amount',   f.amount)         AS meta
  FROM fellowships f
  WHERE f.embedding IS NOT NULL

  UNION ALL

  -- Conferences
  SELECT
    'venue_conference'::TEXT                         AS item_type,
    v.id::TEXT                                       AS item_id,
    v.acronym                                        AS title,
    COALESCE(v.full_name, '')                        AS subtitle,
    1 - (v.embedding <=> query_embedding)            AS similarity,
    NULL::DATE                                       AS deadline,
    COALESCE(v.website, '')                          AS url,
    jsonb_build_object('tier',  v.core_rank,
                       'field', v.field)             AS meta
  FROM venues v
  WHERE v.embedding IS NOT NULL AND v.type = 'conference'

  UNION ALL

  -- Journals
  SELECT
    'venue_journal'::TEXT                            AS item_type,
    v.id::TEXT                                       AS item_id,
    v.acronym                                        AS title,
    COALESCE(v.full_name, '')                        AS subtitle,
    1 - (v.embedding <=> query_embedding)            AS similarity,
    NULL::DATE                                       AS deadline,
    COALESCE(v.website, '')                          AS url,
    jsonb_build_object('tier',  v.core_rank,
                       'field', v.field)             AS meta
  FROM venues v
  WHERE v.embedding IS NOT NULL AND v.type = 'journal'

  ORDER BY similarity DESC
  LIMIT match_count;
END;
$$;
