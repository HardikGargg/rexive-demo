-- ===================================================================
-- 013_taxonomy_labels.sql
-- 2D taxonomy label system for personalized feeds.
-- Creates domain.subfield labels (arXiv-style), user interest
-- mapping, and venue/fellowship label junction tables.
-- Run AFTER 012_match_discovery_threshold.sql.  Idempotent.
-- ===================================================================

-- ─── 1. taxonomy_domain ─────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS taxonomy_domain (
  id          SMALLSERIAL PRIMARY KEY,
  slug        TEXT        NOT NULL UNIQUE,
  label       TEXT        NOT NULL,
  icon        TEXT,            -- optional emoji / icon hint
  sort_order  INT         NOT NULL DEFAULT 0
);

ALTER TABLE taxonomy_domain ENABLE ROW LEVEL SECURITY;
CREATE POLICY "taxonomy_domain_public_read" ON taxonomy_domain FOR SELECT USING (true);

-- ─── 2. taxonomy_label ──────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS taxonomy_label (
  id          SERIAL      PRIMARY KEY,
  domain_id   SMALLINT    NOT NULL REFERENCES taxonomy_domain(id) ON DELETE CASCADE,
  slug        TEXT        NOT NULL UNIQUE,       -- e.g. 'cs.ai'
  short_code  TEXT        NOT NULL,              -- e.g. 'AI'
  label       TEXT        NOT NULL,              -- e.g. 'Artificial Intelligence'
  sort_order  INT         NOT NULL DEFAULT 0
);

ALTER TABLE taxonomy_label ENABLE ROW LEVEL SECURITY;
CREATE POLICY "taxonomy_label_public_read" ON taxonomy_label FOR SELECT USING (true);

CREATE INDEX IF NOT EXISTS idx_taxonomy_label_domain ON taxonomy_label(domain_id);

-- ─── 3. user_interests ──────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS user_interests (
  user_id     INT         NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
  label_id    INT         NOT NULL REFERENCES taxonomy_label(id) ON DELETE CASCADE,
  created_at  TIMESTAMPTZ DEFAULT now(),
  PRIMARY KEY (user_id, label_id)
);

ALTER TABLE user_interests ENABLE ROW LEVEL SECURITY;
CREATE POLICY "user_interests_self" ON user_interests FOR ALL USING (true);

CREATE INDEX IF NOT EXISTS idx_user_interests_user  ON user_interests(user_id);
CREATE INDEX IF NOT EXISTS idx_user_interests_label ON user_interests(label_id);

-- ─── 4. venue_labels ────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS venue_labels (
  venue_id    UUID        NOT NULL REFERENCES venues(id) ON DELETE CASCADE,
  label_id    INT         NOT NULL REFERENCES taxonomy_label(id) ON DELETE CASCADE,
  PRIMARY KEY (venue_id, label_id)
);

ALTER TABLE venue_labels ENABLE ROW LEVEL SECURITY;
CREATE POLICY "venue_labels_public_read" ON venue_labels FOR SELECT USING (true);

CREATE INDEX IF NOT EXISTS idx_venue_labels_venue ON venue_labels(venue_id);
CREATE INDEX IF NOT EXISTS idx_venue_labels_label ON venue_labels(label_id);

-- ─── 5. fellowship_labels ───────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS fellowship_labels (
  fellowship_id TEXT       NOT NULL REFERENCES fellowships(id) ON DELETE CASCADE,
  label_id      INT        NOT NULL REFERENCES taxonomy_label(id) ON DELETE CASCADE,
  PRIMARY KEY (fellowship_id, label_id)
);

ALTER TABLE fellowship_labels ENABLE ROW LEVEL SECURITY;
CREATE POLICY "fellowship_labels_public_read" ON fellowship_labels FOR SELECT USING (true);

CREATE INDEX IF NOT EXISTS idx_fellowship_labels_fellowship ON fellowship_labels(fellowship_id);
CREATE INDEX IF NOT EXISTS idx_fellowship_labels_label      ON fellowship_labels(label_id);


-- ═══════════════════════════════════════════════════════════════════════════
-- SEED: domains
-- ═══════════════════════════════════════════════════════════════════════════
INSERT INTO taxonomy_domain (slug, label, icon, sort_order) VALUES
  ('cs',    'Computer Science',                '💻',  1),
  ('math',  'Mathematics',                     '📐',  2),
  ('phys',  'Physics',                         '⚛️',   3),
  ('bio',   'Life Sciences & Biology',         '🧬',  4),
  ('med',   'Medicine & Health Sciences',      '🏥',  5),
  ('eng',   'Engineering & Technology',        '⚙️',   6),
  ('econ',  'Economics & Finance',             '📊',  7),
  ('biz',   'Business & Management',           '🏢',  8),
  ('soc',   'Social Sciences',                 '🌍',  9),
  ('hum',   'Arts & Humanities',               '📚', 10),
  ('env',   'Environmental & Earth Sciences',  '🌱', 11),
  ('edu',   'Education',                       '🎓', 12),
  ('law',   'Law & Legal Studies',             '⚖️',  13),
  ('agri',  'Agriculture & Food Sciences',     '🌾', 14)
ON CONFLICT (slug) DO NOTHING;


-- ═══════════════════════════════════════════════════════════════════════════
-- SEED: labels (domain.subfield)
-- ═══════════════════════════════════════════════════════════════════════════

-- ── Computer Science ─────────────────────────────────────────────────────
INSERT INTO taxonomy_label (domain_id, slug, short_code, label, sort_order)
SELECT d.id, v.slug, v.short_code, v.label, v.sort_order
FROM taxonomy_domain d,
(VALUES
  ('cs.ai',   'AI',   'Artificial Intelligence',            1),
  ('cs.cv',   'CV',   'Computer Vision',                    2),
  ('cs.lg',   'LG',   'Machine Learning',                   3),
  ('cs.cl',   'CL',   'Computational Linguistics / NLP',    4),
  ('cs.ir',   'IR',   'Information Retrieval',               5),
  ('cs.se',   'SE',   'Software Engineering',                6),
  ('cs.db',   'DB',   'Databases & Information Systems',     7),
  ('cs.hci',  'HCI',  'Human-Computer Interaction',          8),
  ('cs.cr',   'CR',   'Cryptography & Security',             9),
  ('cs.net',  'NET',  'Networking',                         10),
  ('cs.dc',   'DC',   'Distributed & Parallel Computing',  11),
  ('cs.os',   'OS',   'Operating Systems',                  12),
  ('cs.ro',   'RO',   'Robotics',                           13),
  ('cs.gt',   'GT',   'Game Theory',                        14),
  ('cs.gr',   'GR',   'Graphics',                           15),
  ('cs.pl',   'PL',   'Programming Languages',              16),
  ('cs.ds',   'DS',   'Data Structures & Algorithms',       17)
) AS v(slug, short_code, label, sort_order)
WHERE d.slug = 'cs'
ON CONFLICT (slug) DO NOTHING;

-- ── Mathematics ──────────────────────────────────────────────────────────
INSERT INTO taxonomy_label (domain_id, slug, short_code, label, sort_order)
SELECT d.id, v.slug, v.short_code, v.label, v.sort_order
FROM taxonomy_domain d,
(VALUES
  ('math.algebra',       'ALG',   'Algebra',                1),
  ('math.analysis',      'ANA',   'Analysis',               2),
  ('math.combinatorics', 'COMB',  'Combinatorics',          3),
  ('math.geometry',      'GEO',   'Geometry & Topology',    4),
  ('math.probability',   'PROB',  'Probability & Statistics', 5),
  ('math.optimization',  'OPT',   'Optimization',           6),
  ('math.number_theory', 'NT',    'Number Theory',           7),
  ('math.logic',         'LOG',   'Logic',                   8)
) AS v(slug, short_code, label, sort_order)
WHERE d.slug = 'math'
ON CONFLICT (slug) DO NOTHING;

-- ── Physics ──────────────────────────────────────────────────────────────
INSERT INTO taxonomy_label (domain_id, slug, short_code, label, sort_order)
SELECT d.id, v.slug, v.short_code, v.label, v.sort_order
FROM taxonomy_domain d,
(VALUES
  ('phys.astro',            'ASTRO', 'Astrophysics',              1),
  ('phys.condensed_matter', 'CM',    'Condensed Matter',          2),
  ('phys.hep',              'HEP',   'High Energy Physics',       3),
  ('phys.quantum',          'QM',    'Quantum Physics',           4),
  ('phys.optics',           'OPT',   'Optics & Photonics',       5),
  ('phys.nuclear',          'NUC',   'Nuclear Physics',           6)
) AS v(slug, short_code, label, sort_order)
WHERE d.slug = 'phys'
ON CONFLICT (slug) DO NOTHING;

-- ── Life Sciences & Biology ──────────────────────────────────────────────
INSERT INTO taxonomy_label (domain_id, slug, short_code, label, sort_order)
SELECT d.id, v.slug, v.short_code, v.label, v.sort_order
FROM taxonomy_domain d,
(VALUES
  ('bio.genomics',       'GEN',  'Genomics & Genetics',       1),
  ('bio.neuroscience',   'NEURO','Neuroscience',               2),
  ('bio.ecology',        'ECO',  'Ecology & Evolution',        3),
  ('bio.bioinformatics', 'BINF', 'Bioinformatics',             4),
  ('bio.microbiology',   'MICRO','Microbiology',               5),
  ('bio.biochemistry',   'BCHEM','Biochemistry',               6)
) AS v(slug, short_code, label, sort_order)
WHERE d.slug = 'bio'
ON CONFLICT (slug) DO NOTHING;

-- ── Medicine & Health Sciences ───────────────────────────────────────────
INSERT INTO taxonomy_label (domain_id, slug, short_code, label, sort_order)
SELECT d.id, v.slug, v.short_code, v.label, v.sort_order
FROM taxonomy_domain d,
(VALUES
  ('med.clinical',      'CLIN',  'Clinical Medicine',          1),
  ('med.neurology',     'NEUR',  'Neurology',                  2),
  ('med.oncology',      'ONC',   'Oncology',                   3),
  ('med.public_health', 'PH',    'Public Health & Epidemiology', 4),
  ('med.cardiology',    'CARD',  'Cardiology',                 5),
  ('med.psychiatry',    'PSY',   'Psychiatry',                 6)
) AS v(slug, short_code, label, sort_order)
WHERE d.slug = 'med'
ON CONFLICT (slug) DO NOTHING;

-- ── Engineering & Technology ─────────────────────────────────────────────
INSERT INTO taxonomy_label (domain_id, slug, short_code, label, sort_order)
SELECT d.id, v.slug, v.short_code, v.label, v.sort_order
FROM taxonomy_domain d,
(VALUES
  ('eng.electrical',  'EE',    'Electrical & Electronics',   1),
  ('eng.mechanical',  'ME',    'Mechanical Engineering',     2),
  ('eng.civil',       'CE',    'Civil Engineering',          3),
  ('eng.materials',   'MAT',   'Materials Science',          4),
  ('eng.chemical',    'CHE',   'Chemical Engineering',       5),
  ('eng.biomedical',  'BME',   'Biomedical Engineering',     6),
  ('eng.aerospace',   'AERO',  'Aerospace Engineering',      7)
) AS v(slug, short_code, label, sort_order)
WHERE d.slug = 'eng'
ON CONFLICT (slug) DO NOTHING;

-- ── Economics & Finance ──────────────────────────────────────────────────
INSERT INTO taxonomy_label (domain_id, slug, short_code, label, sort_order)
SELECT d.id, v.slug, v.short_code, v.label, v.sort_order
FROM taxonomy_domain d,
(VALUES
  ('econ.finance',       'FIN',   'Finance',               1),
  ('econ.econometrics',  'EMET',  'Econometrics',          2),
  ('econ.development',   'DEV',   'Development Economics', 3),
  ('econ.macro',         'MACRO', 'Macroeconomics',        4),
  ('econ.micro',         'MICRO', 'Microeconomics',        5),
  ('econ.behavioral',    'BEHAV', 'Behavioral Economics',  6)
) AS v(slug, short_code, label, sort_order)
WHERE d.slug = 'econ'
ON CONFLICT (slug) DO NOTHING;

-- ── Business & Management ────────────────────────────────────────────────
INSERT INTO taxonomy_label (domain_id, slug, short_code, label, sort_order)
SELECT d.id, v.slug, v.short_code, v.label, v.sort_order
FROM taxonomy_domain d,
(VALUES
  ('biz.strategy',    'STR',  'Strategy',                 1),
  ('biz.marketing',   'MKT',  'Marketing',                2),
  ('biz.operations',  'OPS',  'Operations & Supply Chain', 3),
  ('biz.accounting',  'ACCT', 'Accounting',               4),
  ('biz.org_behavior','OB',   'Organizational Behavior',  5),
  ('biz.is',          'IS',   'Information Systems',       6)
) AS v(slug, short_code, label, sort_order)
WHERE d.slug = 'biz'
ON CONFLICT (slug) DO NOTHING;

-- ── Social Sciences ──────────────────────────────────────────────────────
INSERT INTO taxonomy_label (domain_id, slug, short_code, label, sort_order)
SELECT d.id, v.slug, v.short_code, v.label, v.sort_order
FROM taxonomy_domain d,
(VALUES
  ('soc.psychology',    'PSYCH', 'Psychology',             1),
  ('soc.sociology',     'SOC',   'Sociology',              2),
  ('soc.polisci',       'POL',   'Political Science',      3),
  ('soc.anthropology',  'ANTH',  'Anthropology',           4),
  ('soc.linguistics',   'LING',  'Linguistics',            5),
  ('soc.geography',     'GEOG',  'Geography',              6)
) AS v(slug, short_code, label, sort_order)
WHERE d.slug = 'soc'
ON CONFLICT (slug) DO NOTHING;

-- ── Arts & Humanities ────────────────────────────────────────────────────
INSERT INTO taxonomy_label (domain_id, slug, short_code, label, sort_order)
SELECT d.id, v.slug, v.short_code, v.label, v.sort_order
FROM taxonomy_domain d,
(VALUES
  ('hum.history',       'HIST',  'History',                1),
  ('hum.philosophy',    'PHIL',  'Philosophy',             2),
  ('hum.literature',    'LIT',   'Literature',             3),
  ('hum.art',           'ART',   'Art & Art History',      4),
  ('hum.religion',      'REL',   'Religious Studies',      5),
  ('hum.classics',      'CLS',   'Classics',              6),
  ('hum.digital',       'DH',    'Digital Humanities',     7)
) AS v(slug, short_code, label, sort_order)
WHERE d.slug = 'hum'
ON CONFLICT (slug) DO NOTHING;

-- ── Environmental & Earth Sciences ───────────────────────────────────────
INSERT INTO taxonomy_label (domain_id, slug, short_code, label, sort_order)
SELECT d.id, v.slug, v.short_code, v.label, v.sort_order
FROM taxonomy_domain d,
(VALUES
  ('env.climate',     'CLIM',  'Climate Science',          1),
  ('env.geology',     'GEOL',  'Geology',                  2),
  ('env.oceanography','OCEAN', 'Oceanography',             3),
  ('env.atmospheric', 'ATMO',  'Atmospheric Science',      4),
  ('env.sustainability','SUST','Sustainability',           5)
) AS v(slug, short_code, label, sort_order)
WHERE d.slug = 'env'
ON CONFLICT (slug) DO NOTHING;

-- ── Education ────────────────────────────────────────────────────────────
INSERT INTO taxonomy_label (domain_id, slug, short_code, label, sort_order)
SELECT d.id, v.slug, v.short_code, v.label, v.sort_order
FROM taxonomy_domain d,
(VALUES
  ('edu.higher_ed',   'HE',    'Higher Education',         1),
  ('edu.edtech',      'ETECH', 'Educational Technology',   2),
  ('edu.stem_ed',     'STEMED','STEM Education',            3),
  ('edu.policy',      'EPOL',  'Education Policy',         4)
) AS v(slug, short_code, label, sort_order)
WHERE d.slug = 'edu'
ON CONFLICT (slug) DO NOTHING;

-- ── Law & Legal Studies ──────────────────────────────────────────────────
INSERT INTO taxonomy_label (domain_id, slug, short_code, label, sort_order)
SELECT d.id, v.slug, v.short_code, v.label, v.sort_order
FROM taxonomy_domain d,
(VALUES
  ('law.constitutional', 'CONST', 'Constitutional Law',     1),
  ('law.international',  'INTL',  'International Law',      2),
  ('law.ip',             'IP',    'Intellectual Property',   3),
  ('law.criminal',       'CRIM',  'Criminal Law',           4)
) AS v(slug, short_code, label, sort_order)
WHERE d.slug = 'law'
ON CONFLICT (slug) DO NOTHING;

-- ── Agriculture & Food Sciences ──────────────────────────────────────────
INSERT INTO taxonomy_label (domain_id, slug, short_code, label, sort_order)
SELECT d.id, v.slug, v.short_code, v.label, v.sort_order
FROM taxonomy_domain d,
(VALUES
  ('agri.crop_science',  'CROP',  'Crop Science',           1),
  ('agri.food_tech',     'FOOD',  'Food Technology',        2),
  ('agri.soil_science',  'SOIL',  'Soil Science',           3),
  ('agri.animal_science','ANIM',  'Animal Science',         4)
) AS v(slug, short_code, label, sort_order)
WHERE d.slug = 'agri'
ON CONFLICT (slug) DO NOTHING;


-- ═══════════════════════════════════════════════════════════════════════════
-- RPC: match_discovery_hybrid — label-boosted unified feed
-- Combines taxonomy label overlap with vector cosine similarity.
-- ═══════════════════════════════════════════════════════════════════════════
CREATE OR REPLACE FUNCTION match_discovery_hybrid(
  p_user_id        INT,
  query_embedding  vector(384) DEFAULT NULL,
  match_count      INT         DEFAULT 40,
  match_threshold  FLOAT       DEFAULT 0.10,
  label_boost      FLOAT       DEFAULT 0.25
)
RETURNS TABLE (
  item_type   TEXT,
  item_id     TEXT,
  title       TEXT,
  subtitle    TEXT,
  similarity  FLOAT,
  label_score FLOAT,
  combined    FLOAT,
  deadline    DATE,
  url         TEXT,
  meta        JSONB
)
LANGUAGE plpgsql STABLE AS $$
DECLARE
  has_labels  BOOLEAN;
  has_vector  BOOLEAN;
BEGIN
  -- check if user has taxonomy labels
  SELECT EXISTS(SELECT 1 FROM user_interests WHERE user_id = p_user_id) INTO has_labels;
  -- check if query embedding was provided
  has_vector := query_embedding IS NOT NULL;

  RETURN QUERY
  WITH user_labels AS (
    SELECT label_id FROM user_interests WHERE user_id = p_user_id
  ),

  -- ─── Fellowships ──────────────────────────────────────────────────────
  fellowship_matches AS (
    SELECT
      'fellowship'::TEXT                                AS item_type,
      f.id::TEXT                                        AS item_id,
      f.name                                            AS title,
      COALESCE(f.funder, '')                            AS subtitle,
      CASE WHEN has_vector AND f.embedding IS NOT NULL
           THEN 1 - (f.embedding <=> query_embedding)
           ELSE 0.0 END                                 AS similarity,
      CASE WHEN has_labels THEN
        COALESCE((
          SELECT COUNT(*)::FLOAT / GREATEST((SELECT COUNT(*) FROM user_labels), 1)
          FROM fellowship_labels fl
          JOIN user_labels ul ON ul.label_id = fl.label_id
          WHERE fl.fellowship_id = f.id
        ), 0.0)
      ELSE 0.0 END                                      AS label_score,
      f.deadline                                         AS deadline,
      COALESCE(f.website, '')                           AS url,
      jsonb_build_object(
        'category', f.category,
        'country',  f.country,
        'amount',   f.amount,
        'domain',   f.domain
      )                                                  AS meta
    FROM fellowships f
    WHERE (NOT has_vector) OR f.embedding IS NOT NULL
  ),

  -- ─── Conferences ──────────────────────────────────────────────────────
  conference_matches AS (
    SELECT
      'venue_conference'::TEXT                           AS item_type,
      v.id::TEXT                                         AS item_id,
      v.acronym                                          AS title,
      COALESCE(v.full_name, '')                          AS subtitle,
      CASE WHEN has_vector AND v.embedding IS NOT NULL
           THEN 1 - (v.embedding <=> query_embedding)
           ELSE 0.0 END                                  AS similarity,
      CASE WHEN has_labels THEN
        COALESCE((
          SELECT COUNT(*)::FLOAT / GREATEST((SELECT COUNT(*) FROM user_labels), 1)
          FROM venue_labels vl
          JOIN user_labels ul ON ul.label_id = vl.label_id
          WHERE vl.venue_id = v.id
        ), 0.0)
      ELSE 0.0 END                                       AS label_score,
      ve.submission_deadline                              AS deadline,
      COALESCE(v.website, '')                            AS url,
      jsonb_build_object(
        'tier',   v.core_rank,
        'field',  v.field,
        'domain', v.domain
      )                                                   AS meta
    FROM venues v
    LEFT JOIN LATERAL (
      SELECT submission_deadline
      FROM venue_events
      WHERE venue_id = v.id AND submission_deadline >= CURRENT_DATE
      ORDER BY submission_deadline
      LIMIT 1
    ) ve ON true
    WHERE v.type = 'conference'
      AND ((NOT has_vector) OR v.embedding IS NOT NULL)
  ),

  -- ─── Journals ─────────────────────────────────────────────────────────
  journal_matches AS (
    SELECT
      'venue_journal'::TEXT                              AS item_type,
      v.id::TEXT                                         AS item_id,
      v.acronym                                          AS title,
      COALESCE(v.full_name, '')                          AS subtitle,
      CASE WHEN has_vector AND v.embedding IS NOT NULL
           THEN 1 - (v.embedding <=> query_embedding)
           ELSE 0.0 END                                  AS similarity,
      CASE WHEN has_labels THEN
        COALESCE((
          SELECT COUNT(*)::FLOAT / GREATEST((SELECT COUNT(*) FROM user_labels), 1)
          FROM venue_labels vl
          JOIN user_labels ul ON ul.label_id = vl.label_id
          WHERE vl.venue_id = v.id
        ), 0.0)
      ELSE 0.0 END                                       AS label_score,
      NULL::DATE                                         AS deadline,
      COALESCE(v.website, '')                            AS url,
      jsonb_build_object(
        'tier',   v.core_rank,
        'field',  v.field,
        'domain', v.domain
      )                                                   AS meta
    FROM venues v
    WHERE v.type = 'journal'
      AND ((NOT has_vector) OR v.embedding IS NOT NULL)
  ),

  -- ─── Union all ────────────────────────────────────────────────────────
  all_items AS (
    SELECT * FROM fellowship_matches
    UNION ALL
    SELECT * FROM conference_matches
    UNION ALL
    SELECT * FROM journal_matches
  )

  SELECT
    a.item_type,
    a.item_id,
    a.title,
    a.subtitle,
    a.similarity,
    a.label_score,
    -- Combined score: weighted blend
    (a.similarity * (1.0 - label_boost) + a.label_score * label_boost) AS combined,
    a.deadline,
    a.url,
    a.meta
  FROM all_items a
  WHERE a.similarity > match_threshold
     OR a.label_score > 0
  ORDER BY
    -- Items with label overlap first, then by combined score
    (CASE WHEN a.label_score > 0 THEN 1 ELSE 0 END) DESC,
    (a.similarity * (1.0 - label_boost) + a.label_score * label_boost) DESC
  LIMIT match_count;
END;
$$;
