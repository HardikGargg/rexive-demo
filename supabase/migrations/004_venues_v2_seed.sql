-- ===================================================================
--  20260517_venues_v2_seed.sql
--  Seed data for Venues v2:
--    1. Research area taxonomy (15 navigable areas)
--    2. Update existing venue rows with dblp_key / ccf_tier
--    3. Insert ~75 CS flagship conferences & journals
--    4. Link venues to research areas via venue_research_area
--
--  Run AFTER 003_venues_v2_schema.sql.
--  Idempotent: uses WHERE NOT EXISTS / UPDATE guards throughout.
-- ===================================================================

-- ─────────────────────────────────────────────────────────────────────────────
-- 1. Research areas — aligned with CS_CATEGORIES from intake_pipeline.py
-- ─────────────────────────────────────────────────────────────────────────────
INSERT INTO research_area (slug, label, sort_order) VALUES
  ('ml',           'Machine Learning',              1),
  ('cv',           'Computer Vision',               2),
  ('nlp',          'Natural Language Processing',   3),
  ('ai',           'Artificial Intelligence',       4),
  ('systems',      'Systems & Architecture',        5),
  ('security',     'Cybersecurity & Cryptography',  6),
  ('databases',    'Databases & Information Systems',7),
  ('hci',          'Human-Computer Interaction',    8),
  ('theory',       'Theoretical Computer Science',  9),
  ('se',           'Software Engineering',          10),
  ('pl',           'Programming Languages',         11),
  ('robotics',     'Robotics',                      12),
  ('graphics',     'Computer Graphics',             13),
  ('ir',           'Information Retrieval',         14),
  ('signal',       'Signal Processing',             15),
  ('interdis',     'Interdisciplinary CS',          16)
ON CONFLICT (slug) DO NOTHING;

-- ─────────────────────────────────────────────────────────────────────────────
-- 2. Update existing venues with dblp_key + ccf_tier
-- ─────────────────────────────────────────────────────────────────────────────
UPDATE venues SET dblp_key = 'conf/cvpr',   ccf_tier = 'A' WHERE acronym = 'CVPR';
UPDATE venues SET dblp_key = 'conf/nips',   ccf_tier = 'A' WHERE acronym = 'NeurIPS';
UPDATE venues SET dblp_key = 'conf/icml',   ccf_tier = 'A' WHERE acronym = 'ICML';
UPDATE venues SET dblp_key = 'conf/iccv',   ccf_tier = 'A' WHERE acronym = 'ICCV';
UPDATE venues SET dblp_key = 'conf/eccv',   ccf_tier = 'B' WHERE acronym = 'ECCV';
UPDATE venues SET dblp_key = 'conf/acl',    ccf_tier = 'A' WHERE acronym = 'ACL';
UPDATE venues SET dblp_key = 'conf/emnlp',  ccf_tier = 'B' WHERE acronym = 'EMNLP';
UPDATE venues SET dblp_key = 'conf/iclr',   ccf_tier = 'A' WHERE acronym = 'ICLR';
UPDATE venues SET dblp_key = 'conf/aaai',   ccf_tier = 'A' WHERE acronym = 'AAAI';
UPDATE venues SET dblp_key = 'conf/kdd',    ccf_tier = 'A' WHERE acronym = 'SIGKDD';
UPDATE venues SET dblp_key = 'journals/jmlr',ccf_tier = 'A', accepts_submissions_year_round = TRUE WHERE acronym = 'JMLR';
UPDATE venues SET ccf_tier = 'A', accepts_submissions_year_round = TRUE WHERE acronym = 'Nature MI';
UPDATE venues SET dblp_key = 'journals/pami',ccf_tier = 'A', accepts_submissions_year_round = TRUE WHERE acronym = 'TPAMI';
UPDATE venues SET dblp_key = 'journals/ai',  ccf_tier = 'A', accepts_submissions_year_round = TRUE WHERE acronym = 'AIJ';
UPDATE venues SET dblp_key = 'journals/tkde',ccf_tier = 'A', accepts_submissions_year_round = TRUE WHERE acronym = 'TKDE';

-- ─────────────────────────────────────────────────────────────────────────────
-- 3. Insert new venues
--    Format: (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
-- ─────────────────────────────────────────────────────────────────────────────

-- ── ML / AI Conferences ────────────────────────────────────────────────────
INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','IJCAI','International Joint Conference on Artificial Intelligence','A*','A',195,'Artificial Intelligence','https://www.ijcai.org','conf/ijcai'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='IJCAI');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','UAI','Conference on Uncertainty in Artificial Intelligence','A','B',89,'Machine Learning / AI','https://www.auai.org','conf/uai'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='UAI');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','AISTATS','International Conference on Artificial Intelligence and Statistics','A','B',97,'Machine Learning','https://aistats.org','conf/aistats'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='AISTATS');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','ECML-PKDD','European Conference on Machine Learning and Principles and Practice of Knowledge Discovery in Databases','A','B',85,'Machine Learning','https://ecmlpkdd.org','conf/pkdd'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='ECML-PKDD');

-- ── Computer Vision Conferences ────────────────────────────────────────────
INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','WACV','IEEE/CVF Winter Conference on Applications of Computer Vision','A','N/A',55,'Computer Vision','https://wacv.thecvf.com','conf/wacv'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='WACV');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','BMVC','British Machine Vision Conference','B','N/A',62,'Computer Vision','https://bmvc2024.org','conf/bmvc'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='BMVC');

-- ── NLP Conferences ────────────────────────────────────────────────────────
INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','NAACL','Annual Conference of the North American Chapter of the Association for Computational Linguistics','A*','B',182,'Natural Language Processing','https://naacl.org','conf/naacl'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='NAACL');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','COLING','International Conference on Computational Linguistics','A','B',141,'Natural Language Processing','https://coling2025.org','conf/coling'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='COLING');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','EACL','Conference of the European Chapter of the Association for Computational Linguistics','A','N/A',89,'Natural Language Processing','https://2024.eacl.org','conf/eacl'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='EACL');

-- ── Systems Conferences ────────────────────────────────────────────────────
INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','SOSP','ACM Symposium on Operating Systems Principles','A*','A',182,'Operating Systems','https://sosp.org','conf/sosp'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='SOSP');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','OSDI','USENIX Symposium on Operating Systems Design and Implementation','A*','A',168,'Operating Systems','https://www.usenix.org/conference/osdi24','conf/osdi'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='OSDI');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','EuroSys','European Conference on Computer Systems','A*','B',118,'Systems','https://eurosys2025.github.io','conf/eurosys'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='EuroSys');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','NSDI','USENIX Symposium on Networked Systems Design and Implementation','A*','A',138,'Networking','https://www.usenix.org/conference/nsdi25','conf/nsdi'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='NSDI');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','SIGCOMM','ACM Special Interest Group on Data Communication','A*','A',199,'Networking','https://sigcomm.org','conf/sigcomm'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='SIGCOMM');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','MICRO','IEEE/ACM International Symposium on Microarchitecture','A*','A',168,'Computer Architecture','https://microarch.org','conf/micro'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='MICRO');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','ISCA','International Symposium on Computer Architecture','A*','A',205,'Computer Architecture','https://iscaconf.org','conf/isca'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='ISCA');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','HPCA','IEEE International Symposium on High-Performance Computer Architecture','A*','A',142,'Computer Architecture','https://hpca-conf.org','conf/hpca'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='HPCA');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','ATC','USENIX Annual Technical Conference','A','A',115,'Systems','https://www.usenix.org/conference/atc24','conf/usenix'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='ATC');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','SoCC','ACM Symposium on Cloud Computing','A','B',63,'Distributed Systems / Cloud','https://acmsocc.org','conf/cloud'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='SoCC');

-- ── Security Conferences ───────────────────────────────────────────────────
INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','IEEE S&P','IEEE Symposium on Security and Privacy','A*','A',178,'Cybersecurity','https://sp2025.ieee-security.org','conf/sp'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='IEEE S&P');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','CCS','ACM Conference on Computer and Communications Security','A*','A',215,'Cybersecurity','https://sigsac.org/ccs','conf/ccs'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='CCS');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','USENIX Sec','USENIX Security Symposium','A*','A',182,'Cybersecurity','https://www.usenix.org/conference/usenixsecurity25','conf/uss'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='USENIX Sec');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','NDSS','Network and Distributed System Security Symposium','A*','B',145,'Cybersecurity','https://www.ndss-symposium.org','conf/ndss'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='NDSS');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','CRYPTO','International Cryptology Conference','A*','B',162,'Cryptography','https://crypto.iacr.org','conf/crypto'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='CRYPTO');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','EUROCRYPT','Annual International Conference on the Theory and Applications of Cryptographic Techniques','A*','B',148,'Cryptography','https://eurocrypt.iacr.org','conf/eurocrypt'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='EUROCRYPT');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','ASIACRYPT','Annual International Conference on the Theory and Application of Cryptology and Information Security','A','B',125,'Cryptography','https://asiacrypt.iacr.org','conf/asiacrypt'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='ASIACRYPT');

-- ── Database Conferences ───────────────────────────────────────────────────
INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','SIGMOD','ACM International Conference on Management of Data','A*','A',228,'Databases','https://sigmod.org','conf/sigmod'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='SIGMOD');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','VLDB','International Conference on Very Large Data Bases','A*','A',221,'Databases','https://vldb.org','conf/vldb'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='VLDB');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','ICDE','IEEE International Conference on Data Engineering','A*','A',176,'Databases','https://icde2025.github.io','conf/icde'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='ICDE');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','PODS','ACM Symposium on Principles of Database Systems','A*','B',137,'Databases / Theory','https://sigmod.org/pods','conf/pods'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='PODS');

-- ── HCI Conferences ────────────────────────────────────────────────────────
INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','CHI','ACM Conference on Human Factors in Computing Systems','A*','A',290,'Human-Computer Interaction','https://chi2025.acm.org','conf/chi'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='CHI');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','UIST','ACM Symposium on User Interface Software and Technology','A*','B',148,'Human-Computer Interaction','https://uist.acm.org','conf/uist'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='UIST');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','CSCW','ACM Conference on Computer-Supported Cooperative Work and Social Computing','A*','A',168,'Human-Computer Interaction','https://cscw.acm.org','conf/cscw'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='CSCW');

-- ── Theory Conferences ─────────────────────────────────────────────────────
INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','STOC','ACM Symposium on Theory of Computing','A*','A',193,'Theory of Computation','https://stoc.acm.org','conf/stoc'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='STOC');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','FOCS','IEEE Symposium on Foundations of Computer Science','A*','A',181,'Theory of Computation','https://focs.computer.org','conf/focs'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='FOCS');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','SODA','ACM-SIAM Symposium on Discrete Algorithms','A*','B',158,'Algorithms','https://siam.org/conferences/cm/conference/soda25','conf/soda'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='SODA');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','LICS','ACM/IEEE Symposium on Logic in Computer Science','A*','B',125,'Logic / Theory','https://lics.siglog.org','conf/lics'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='LICS');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','ICALP','International Colloquium on Automata, Languages and Programming','A*','B',112,'Theory of Computation','https://icalp2025.github.io','conf/icalp'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='ICALP');

-- ── Software Engineering Conferences ──────────────────────────────────────
INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','ICSE','International Conference on Software Engineering','A*','A',188,'Software Engineering','https://conf.researchr.org/home/icse-2025','conf/icse'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='ICSE');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','FSE','ACM International Conference on the Foundations of Software Engineering','A*','A',162,'Software Engineering','https://conf.researchr.org/home/fse-2025','conf/sigsoft'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='FSE');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','ASE','IEEE/ACM International Conference on Automated Software Engineering','A*','A',125,'Software Engineering','https://conf.researchr.org/home/ase-2024','conf/kbse'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='ASE');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','ISSTA','International Symposium on Software Testing and Analysis','A','A',108,'Software Engineering','https://conf.researchr.org/home/issta-2024','conf/issta'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='ISSTA');

-- ── Programming Languages Conferences ─────────────────────────────────────
INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','PLDI','ACM SIGPLAN Conference on Programming Language Design and Implementation','A*','A',168,'Programming Languages','https://pldi25.sigplan.org','conf/pldi'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='PLDI');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','POPL','ACM SIGPLAN Symposium on Principles of Programming Languages','A*','A',162,'Programming Languages','https://popl25.sigplan.org','conf/popl'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='POPL');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','OOPSLA','ACM SIGPLAN International Conference on Object-Oriented Programming, Systems, Languages, and Applications','A*','A',148,'Programming Languages','https://2024.splashcon.org/track/splash-2024-oopsla','conf/oopsla'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='OOPSLA');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','ECOOP','European Conference on Object-Oriented Programming','A','B',98,'Programming Languages','https://2024.ecoop.org','conf/ecoop'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='ECOOP');

-- ── Robotics Conferences ───────────────────────────────────────────────────
INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','ICRA','IEEE International Conference on Robotics and Automation','A*','B',218,'Robotics','https://2025.ieee-icra.org','conf/icra'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='ICRA');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','IROS','IEEE/RSJ International Conference on Intelligent Robots and Systems','A*','C',182,'Robotics','https://iros2024.org','conf/iros'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='IROS');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','RSS','Robotics: Science and Systems','A*','B',115,'Robotics','https://roboticsconference.org','conf/rss'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='RSS');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','CoRL','Conference on Robot Learning','A','N/A',62,'Robotics / Machine Learning','https://corl.org','conf/corl'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='CoRL');

-- ── Graphics Conferences ───────────────────────────────────────────────────
INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','SIGGRAPH','ACM SIGGRAPH Annual Conference','A*','A',262,'Computer Graphics','https://s2025.siggraph.org','conf/siggraph'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='SIGGRAPH');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','SIGGRAPH Asia','ACM SIGGRAPH Asia','A*','A',131,'Computer Graphics','https://asia.siggraph.org','conf/siggrapha'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='SIGGRAPH Asia');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','IEEE VIS','IEEE Visualization Conference','A*','B',121,'Visualization / Computer Graphics','https://ieeevis.org','conf/visualization'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='IEEE VIS');

-- ── Information Retrieval / Data Mining Conferences ───────────────────────
INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','SIGIR','ACM International Conference on Research and Development in Information Retrieval','A*','A',220,'Information Retrieval','https://sigir2025.dei.unipd.it','conf/sigir'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='SIGIR');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','WWW','The Web Conference','A*','A',250,'Web / Information Retrieval','https://www2025.thewebconf.org','conf/www'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='WWW');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','ICDM','IEEE International Conference on Data Mining','A*','B',165,'Data Mining','https://icdm.org','conf/icdm'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='ICDM');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','RecSys','ACM Conference on Recommender Systems','A','B',88,'Recommender Systems','https://recsys.acm.org','conf/recsys'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='RecSys');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','CIKM','ACM International Conference on Information and Knowledge Management','A','B',135,'Information Retrieval / Knowledge Management','https://cikm2024.github.io','conf/cikm'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='CIKM');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','WSDM','ACM International Conference on Web Search and Data Mining','A','B',96,'Web / Data Mining','https://wsdm-conference.org','conf/wsdm'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='WSDM');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key)
SELECT 'conference','ECIR','European Conference on Information Retrieval','A','C',72,'Information Retrieval','https://ecir2025.eu','conf/ecir'
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='ECIR');

-- ─────────────────────────────────────────────────────────────────────────────
-- JOURNALS
-- ─────────────────────────────────────────────────────────────────────────────

-- ── ML / AI Journals ──────────────────────────────────────────────────────
INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key, accepts_submissions_year_round)
SELECT 'journal','Neural Networks','Neural Networks (Elsevier)','A','B',112,'Machine Learning','https://sciencedirect.com/journal/neural-networks','journals/nn',TRUE
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='Neural Networks');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key, accepts_submissions_year_round)
SELECT 'journal','Pattern Rec.','Pattern Recognition (Elsevier)','A','B',118,'Machine Learning / Computer Vision','https://sciencedirect.com/journal/pattern-recognition','journals/pr',TRUE
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='Pattern Rec.');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key, accepts_submissions_year_round)
SELECT 'journal','TNNLS','IEEE Transactions on Neural Networks and Learning Systems','A*','A',125,'Machine Learning','https://ieeexplore.ieee.org/xpl/RecentIssue.jsp?punumber=5962385','journals/tnn',TRUE
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='TNNLS');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key, accepts_submissions_year_round)
SELECT 'journal','MLJ','Machine Learning (Springer)','A','B',92,'Machine Learning','https://link.springer.com/journal/10994','journals/ml',TRUE
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='MLJ');

-- ── NLP Journals ──────────────────────────────────────────────────────────
INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key, accepts_submissions_year_round)
SELECT 'journal','CL','Computational Linguistics (MIT Press)','A*','B',95,'Natural Language Processing','https://direct.mit.edu/coli','journals/coling',TRUE
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='CL');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key, accepts_submissions_year_round)
SELECT 'journal','TACL','Transactions of the Association for Computational Linguistics','A*','B',82,'Natural Language Processing','https://tacl2013.cs.columbia.edu/ojs/index.php/tacl','journals/tacl',TRUE
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='TACL');

-- ── Systems / Networking Journals ─────────────────────────────────────────
INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key, accepts_submissions_year_round)
SELECT 'journal','ToC','IEEE Transactions on Computers','A*','A',118,'Computer Architecture / Systems','https://ieeexplore.ieee.org/xpl/RecentIssue.jsp?punumber=12','journals/tc',TRUE
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='ToC');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key, accepts_submissions_year_round)
SELECT 'journal','ToN','IEEE/ACM Transactions on Networking','A*','A',105,'Networking','https://ieeexplore.ieee.org/xpl/RecentIssue.jsp?punumber=90','journals/tnet',TRUE
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='ToN');

-- ── Security Journals ─────────────────────────────────────────────────────
INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key, accepts_submissions_year_round)
SELECT 'journal','TIFS','IEEE Transactions on Information Forensics and Security','A*','A',132,'Cybersecurity','https://ieeexplore.ieee.org/xpl/RecentIssue.jsp?punumber=10206','journals/tifs',TRUE
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='TIFS');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key, accepts_submissions_year_round)
SELECT 'journal','TOPS','ACM Transactions on Privacy and Security','A','B',95,'Cybersecurity','https://dl.acm.org/journal/tops','journals/tissec',TRUE
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='TOPS');

-- ── Database Journals ─────────────────────────────────────────────────────
INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key, accepts_submissions_year_round)
SELECT 'journal','TODS','ACM Transactions on Database Systems','A*','A',112,'Databases','https://dl.acm.org/journal/tods','journals/tods',TRUE
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='TODS');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key, accepts_submissions_year_round)
SELECT 'journal','VLDBJ','The VLDB Journal','A*','A',108,'Databases','https://link.springer.com/journal/778','journals/vldb',TRUE
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='VLDBJ');

-- ── HCI Journals ──────────────────────────────────────────────────────────
INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key, accepts_submissions_year_round)
SELECT 'journal','TOCHI','ACM Transactions on Computer-Human Interaction','A*','B',82,'Human-Computer Interaction','https://dl.acm.org/journal/tochi','journals/tochi',TRUE
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='TOCHI');

-- ── Theory Journals ───────────────────────────────────────────────────────
INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key, accepts_submissions_year_round)
SELECT 'journal','JACM','Journal of the ACM','A*','A',148,'Theory of Computation','https://dl.acm.org/journal/jacm','journals/jacm',TRUE
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='JACM');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key, accepts_submissions_year_round)
SELECT 'journal','SICOMP','SIAM Journal on Computing','A*','A',112,'Algorithms / Complexity','https://epubs.siam.org/journal/smjcat','journals/siamcomp',TRUE
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='SICOMP');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key, accepts_submissions_year_round)
SELECT 'journal','Algorithmica','Algorithmica (Springer)','A','B',75,'Algorithms','https://link.springer.com/journal/453','journals/algorithmica',TRUE
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='Algorithmica');

-- ── Software Engineering Journals ─────────────────────────────────────────
INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key, accepts_submissions_year_round)
SELECT 'journal','TSE','IEEE Transactions on Software Engineering','A*','A',138,'Software Engineering','https://ieeexplore.ieee.org/xpl/RecentIssue.jsp?punumber=32','journals/tse',TRUE
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='TSE');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key, accepts_submissions_year_round)
SELECT 'journal','TOSEM','ACM Transactions on Software Engineering and Methodology','A*','A',112,'Software Engineering','https://dl.acm.org/journal/tosem','journals/tosem',TRUE
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='TOSEM');

-- ── Programming Languages Journals ────────────────────────────────────────
INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key, accepts_submissions_year_round)
SELECT 'journal','TOPLAS','ACM Transactions on Programming Languages and Systems','A*','A',92,'Programming Languages','https://dl.acm.org/journal/toplas','journals/toplas',TRUE
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='TOPLAS');

-- ── Robotics Journals ─────────────────────────────────────────────────────
INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key, accepts_submissions_year_round)
SELECT 'journal','RA-L','IEEE Robotics and Automation Letters','A*','B',95,'Robotics','https://ieeexplore.ieee.org/xpl/RecentIssue.jsp?punumber=7083369','journals/ral',TRUE
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='RA-L');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key, accepts_submissions_year_round)
SELECT 'journal','IJRR','International Journal of Robotics Research','A*','B',128,'Robotics','https://journals.sagepub.com/home/ijr','journals/ijrr',TRUE
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='IJRR');

-- ── Graphics Journals ─────────────────────────────────────────────────────
INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key, accepts_submissions_year_round)
SELECT 'journal','TOG','ACM Transactions on Graphics','A*','A',182,'Computer Graphics','https://dl.acm.org/journal/tog','journals/tog',TRUE
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='TOG');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key, accepts_submissions_year_round)
SELECT 'journal','TVCG','IEEE Transactions on Visualization and Computer Graphics','A*','A',145,'Computer Graphics / Visualization','https://ieeexplore.ieee.org/xpl/RecentIssue.jsp?punumber=2945','journals/tvcg',TRUE
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='TVCG');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key, accepts_submissions_year_round)
SELECT 'journal','IJCV','International Journal of Computer Vision','A*','B',148,'Computer Vision','https://link.springer.com/journal/11263','journals/ijcv',TRUE
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='IJCV');

-- ── Information Retrieval Journals ────────────────────────────────────────
INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key, accepts_submissions_year_round)
SELECT 'journal','TOIS','ACM Transactions on Information Systems','A*','A',95,'Information Retrieval','https://dl.acm.org/journal/tois','journals/tois',TRUE
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='TOIS');

INSERT INTO venues (type, acronym, full_name, core_rank, ccf_tier, h_index, field, website, dblp_key, accepts_submissions_year_round)
SELECT 'journal','IRJ','Information Retrieval Journal (Springer)','A','C',72,'Information Retrieval','https://link.springer.com/journal/10791','journals/ir',TRUE
WHERE NOT EXISTS (SELECT 1 FROM venues WHERE acronym='IRJ');

-- ─────────────────────────────────────────────────────────────────────────────
-- 4. Link venues to research areas via venue_research_area
-- ─────────────────────────────────────────────────────────────────────────────

-- Helper: link a set of acronyms to one area slug
-- We repeat this pattern for each area.

-- ── Machine Learning ──────────────────────────────────────────────────────
INSERT INTO venue_research_area (venue_id, area_id)
SELECT v.id, ra.id FROM venues v, research_area ra
WHERE v.acronym IN ('NeurIPS','ICML','ICLR','UAI','AISTATS','ECML-PKDD','JMLR','Nature MI','TNNLS','Neural Networks','Pattern Rec.','MLJ')
  AND ra.slug = 'ml'
ON CONFLICT DO NOTHING;

-- ── Computer Vision ───────────────────────────────────────────────────────
INSERT INTO venue_research_area (venue_id, area_id)
SELECT v.id, ra.id FROM venues v, research_area ra
WHERE v.acronym IN ('CVPR','ICCV','ECCV','WACV','BMVC','TPAMI','IJCV','Pattern Rec.')
  AND ra.slug = 'cv'
ON CONFLICT DO NOTHING;

-- ── Natural Language Processing ───────────────────────────────────────────
INSERT INTO venue_research_area (venue_id, area_id)
SELECT v.id, ra.id FROM venues v, research_area ra
WHERE v.acronym IN ('ACL','EMNLP','NAACL','COLING','EACL','CL','TACL')
  AND ra.slug = 'nlp'
ON CONFLICT DO NOTHING;

-- ── Artificial Intelligence ───────────────────────────────────────────────
INSERT INTO venue_research_area (venue_id, area_id)
SELECT v.id, ra.id FROM venues v, research_area ra
WHERE v.acronym IN ('AAAI','IJCAI','UAI','AIJ','Nature MI')
  AND ra.slug = 'ai'
ON CONFLICT DO NOTHING;

-- ── Systems & Architecture ────────────────────────────────────────────────
INSERT INTO venue_research_area (venue_id, area_id)
SELECT v.id, ra.id FROM venues v, research_area ra
WHERE v.acronym IN ('SOSP','OSDI','EuroSys','NSDI','SIGCOMM','MICRO','ISCA','HPCA','ATC','SoCC','ToC','ToN')
  AND ra.slug = 'systems'
ON CONFLICT DO NOTHING;

-- ── Security ──────────────────────────────────────────────────────────────
INSERT INTO venue_research_area (venue_id, area_id)
SELECT v.id, ra.id FROM venues v, research_area ra
WHERE v.acronym IN ('IEEE S&P','CCS','USENIX Sec','NDSS','CRYPTO','EUROCRYPT','ASIACRYPT','TIFS','TOPS')
  AND ra.slug = 'security'
ON CONFLICT DO NOTHING;

-- ── Databases ─────────────────────────────────────────────────────────────
INSERT INTO venue_research_area (venue_id, area_id)
SELECT v.id, ra.id FROM venues v, research_area ra
WHERE v.acronym IN ('SIGMOD','VLDB','ICDE','PODS','TKDE','TODS','VLDBJ')
  AND ra.slug = 'databases'
ON CONFLICT DO NOTHING;

-- ── HCI ───────────────────────────────────────────────────────────────────
INSERT INTO venue_research_area (venue_id, area_id)
SELECT v.id, ra.id FROM venues v, research_area ra
WHERE v.acronym IN ('CHI','UIST','CSCW','TOCHI')
  AND ra.slug = 'hci'
ON CONFLICT DO NOTHING;

-- ── Theory ────────────────────────────────────────────────────────────────
INSERT INTO venue_research_area (venue_id, area_id)
SELECT v.id, ra.id FROM venues v, research_area ra
WHERE v.acronym IN ('STOC','FOCS','SODA','LICS','ICALP','JACM','SICOMP','Algorithmica','PODS')
  AND ra.slug = 'theory'
ON CONFLICT DO NOTHING;

-- ── Software Engineering ──────────────────────────────────────────────────
INSERT INTO venue_research_area (venue_id, area_id)
SELECT v.id, ra.id FROM venues v, research_area ra
WHERE v.acronym IN ('ICSE','FSE','ASE','ISSTA','TSE','TOSEM')
  AND ra.slug = 'se'
ON CONFLICT DO NOTHING;

-- ── Programming Languages ─────────────────────────────────────────────────
INSERT INTO venue_research_area (venue_id, area_id)
SELECT v.id, ra.id FROM venues v, research_area ra
WHERE v.acronym IN ('PLDI','POPL','OOPSLA','ECOOP','TOPLAS')
  AND ra.slug = 'pl'
ON CONFLICT DO NOTHING;

-- ── Robotics ──────────────────────────────────────────────────────────────
INSERT INTO venue_research_area (venue_id, area_id)
SELECT v.id, ra.id FROM venues v, research_area ra
WHERE v.acronym IN ('ICRA','IROS','RSS','CoRL','RA-L','IJRR')
  AND ra.slug = 'robotics'
ON CONFLICT DO NOTHING;

-- ── Computer Graphics ─────────────────────────────────────────────────────
INSERT INTO venue_research_area (venue_id, area_id)
SELECT v.id, ra.id FROM venues v, research_area ra
WHERE v.acronym IN ('SIGGRAPH','SIGGRAPH Asia','IEEE VIS','TOG','TVCG')
  AND ra.slug = 'graphics'
ON CONFLICT DO NOTHING;

-- ── Information Retrieval ─────────────────────────────────────────────────
INSERT INTO venue_research_area (venue_id, area_id)
SELECT v.id, ra.id FROM venues v, research_area ra
WHERE v.acronym IN ('SIGIR','WWW','SIGKDD','ICDM','RecSys','CIKM','WSDM','ECIR','TOIS','IRJ')
  AND ra.slug = 'ir'
ON CONFLICT DO NOTHING;

-- ── Cross-listed: ML venues also in AI ───────────────────────────────────
INSERT INTO venue_research_area (venue_id, area_id)
SELECT v.id, ra.id FROM venues v, research_area ra
WHERE v.acronym IN ('NeurIPS','ICML','ICLR','AISTATS','JMLR','TNNLS','Nature MI')
  AND ra.slug = 'ai'
ON CONFLICT DO NOTHING;

-- ── Cross-listed: Vision venues in ML (deep-learning heavy) ──────────────
INSERT INTO venue_research_area (venue_id, area_id)
SELECT v.id, ra.id FROM venues v, research_area ra
WHERE v.acronym IN ('CVPR','ICCV','ECCV','WACV')
  AND ra.slug = 'ml'
ON CONFLICT DO NOTHING;

-- ── Cross-listed: Robotics venues in ML ───────────────────────────────────
INSERT INTO venue_research_area (venue_id, area_id)
SELECT v.id, ra.id FROM venues v, research_area ra
WHERE v.acronym IN ('CoRL','ICRA','IROS')
  AND ra.slug = 'ml'
ON CONFLICT DO NOTHING;

-- ─────────────────────────────────────────────────────────────────────────────
-- Verify counts
-- ─────────────────────────────────────────────────────────────────────────────
SELECT type, COUNT(*) AS count FROM venues GROUP BY type ORDER BY type;
SELECT ra.slug, COUNT(vra.venue_id) AS venue_count
FROM research_area ra
LEFT JOIN venue_research_area vra ON vra.area_id = ra.id
GROUP BY ra.slug, ra.sort_order
ORDER BY ra.sort_order;
