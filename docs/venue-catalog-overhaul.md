# Venue Catalog Overhaul — Runbook

> Living document. Last updated: 2026-05-25.

## Overview

Transforms the legacy flat `conferences_database.csv` (8-column, CS-heavy) into a
domain-balanced, multi-file venue catalog under `data/venues/` with structured
metadata, quality tiers, real URLs, and Rexive-ready import fields.

---

## File Layout

```
data/venues/
  catalog.csv            # canonical venue series — source of truth
  aliases.csv            # acronym / name variants for search
  domains.csv            # domain + subfield taxonomy
  quarantine.csv         # low-confidence rows (NOT imported)
  enrichment_log.csv     # per-row field change audit trail
  validation_report.json # latest validation output
```

Legacy backup: `conferences_database.legacy.csv` (immutable snapshot of original)

---

## Column Definitions — catalog.csv

| Column | Type | Required | Notes |
|---|---|---|---|
| `venue_key` | string | yes | Stable slug: `neurips`, `nejm` (unique, lowercase) |
| `acronym` | string | yes | Display acronym |
| `full_name` | string | yes | Clean name without rank suffix |
| `type` | enum | yes | `conference` \| `journal` |
| `domain` | string | yes | Top-level field slug (see taxonomy) |
| `subfield` | string | no | e.g. `oncology`, `ai_ml` |
| `rank_tier` | string | no | `A+`, `A`, `B`, `C`, `N/A`, `Unranked` |
| `rank_source` | string | no | `CORE`, `CCF`, `ABDC`, `Scimago`, `Manual`, `Google Scholar h5` |
| `website` | url | no | Real venue URL; empty if unknown |
| `issn` | string | journals | e.g. `0028-4793` |
| `dblp_key` | string | no | e.g. `conf/nips` |
| `openalex_id` | string | no | e.g. `S1234567890` |
| `country_scope` | string | no | `Global`, `India-friendly`, `Regional` |
| `submission_model` | string | no | `annual_cfp`, `rolling`, `unknown` |
| `source` | string | yes | Original provenance string |
| `source_quality` | enum | yes | `verified`, `curated`, `indexed`, `low_confidence` |
| `legacy_category` | string | no | Original `Category` column (audit only) |
| `notes` | string | no | Free text |

---

## Domain Taxonomy

14 top-level domains replacing CS-centric categories:

| Slug | Label |
|---|---|
| `medicine` | Medicine & Health Sciences |
| `life_sciences` | Life Sciences & Biology |
| `physical_sciences` | Physical Sciences & Mathematics |
| `engineering` | Engineering & Technology |
| `computer_science` | Computer Science |
| `business_economics` | Business & Economics |
| `management_logistics` | Management & Logistics |
| `social_sciences` | Social Sciences |
| `humanities_arts` | Humanities & Arts |
| `law` | Law & Legal Studies |
| `environmental_earth` | Environmental & Earth Sciences |
| `agriculture_food` | Agriculture & Food Sciences |
| `education` | Education |
| `multidisciplinary` | Multidisciplinary |

Full taxonomy with subfields lives in `data/venues/domains.csv`.

---

## Source Quality Tiers

| Tier | Sources | Website policy |
|---|---|---|
| `verified` | Rexive Non-CS Top 20, rows with real publisher URLs | Keep URL |
| `curated` | CCF-Deadlines, Rexive Curated *, Global Field Catalog | Keep URL |
| `indexed` | IIT Indore CSE List (915 rows) | Placeholder cleared; enrich from CCF/DBLP |
| `low_confidence` | Academics Conference Network, Research Conferences India, CPCI | Moved to `quarantine.csv` |

---

## Re-running Each Script

### Phase 1 — Normalize (one-shot migration)

```powershell
cd h:\rexive
python scripts/normalize_venue_catalog.py
```

Reads `conferences_database.legacy.csv` → writes `data/venues/catalog.csv`,
`quarantine.csv`, `domains.csv`, `aliases.csv` (stub), `enrichment_log.csv`.

**Re-run only if:** the legacy CSV changes or domain mapping is updated.

---

### Phase 2 — Enrich (external APIs, ~1-2 days runtime)

```powershell
python scripts/enrich_venue_catalog.py          # all phases
python scripts/enrich_venue_catalog.py --only 2a  # CCF-Deadlines only
python scripts/enrich_venue_catalog.py --dry-run  # preview changes
```

Phases:
- **2a** CCF-Deadlines YAML → `website`, `dblp_key`, refined `rank_tier` for CS rows
- **2b** DBLP venue search API fallback for CS rows still missing `dblp_key`
- **2c** OpenAlex `/sources` search → `issn`, `openalex_id`, `website` for journals
- **2d** Crossref ISSN confirmation for journals

Rate-limited to 1 req/s. All field changes logged to `enrichment_log.csv`.

Requires: `pip install pyyaml`

**Acceptance targets after Phase 2:**
- CS rows: ≥70% have `website` or `dblp_key`
- Journals: ≥80% have `issn` or `openalex_id`

---

### Phase 3 — Aliases

```powershell
python scripts/build_venue_aliases.py
```

Writes `data/venues/aliases.csv` with:
- ~90 manually seeded venue name collisions
- Auto-generated acronym variants (stripped punctuation, lowercase)
- Acronym alias for every catalog row

**Re-run after:** Phase 1 or Phase 4 (adds new rows).

---

### Phase 4 — Expand Non-CS Domains

```powershell
python scripts/add_domain_venues.py                  # all domains
python scripts/add_domain_venues.py --domain medicine # one domain
python scripts/add_domain_venues.py --dry-run         # preview
```

Appends curated/verified venues for: `medicine`, `life_sciences`,
`physical_sciences`, `law`, `business_economics`, `social_sciences`,
`humanities_arts`, `education`, `environmental_earth`, `management_logistics`.

Never downgrades existing `source_quality`. Deduplicates on normalized acronym.

**To add more venues:** edit the `*_VENUES` lists in `scripts/add_domain_venues.py`
and re-run. Prefer `source_quality=curated` (manually verified) over bulk scrapes.

---

### Phase 5 — Validate

```powershell
python scripts/validate_venue_catalog.py          # exits 0 if no errors
python scripts/validate_venue_catalog.py --strict # warnings also fail
```

Checks:
- Required fields per type
- Duplicate `venue_key` (error) / duplicate acronym across domains (warning)
- No placeholder URLs
- ISSN format for journals
- `rank_tier` and `type` enum membership
- `domain` slug exists in `domains.csv`
- Orphan aliases

Output: console report + `data/venues/validation_report.json`

**Run after every pipeline step.**

---

## Success Metrics (Phase 5 baseline)

| Metric | After Phase 1+4 | After Phase 2 (target) |
|---|---|---|
| Total rows | 1,714 | — |
| Placeholder IIT URLs | **0** | 0 |
| Rows missing required fields | **0** | 0 |
| CS share | 61.7% | (target ≤35% via Phase 4 expansion) |
| CS URL/DBLP coverage | 17.2% | ≥70% |
| Journal ID coverage | 18.4% | ≥80% |
| Aliases | **1,740** | ≥50 ✓ |
| Quarantined rows | **17** | — |
| Validation errors | **0** | 0 |

Note: CS URL coverage and journal ID coverage are targets for Phase 2 (enrichment
requires external API calls). CS share target of ≤35% requires continued Phase 4
expansion (currently ~400+ additional non-CS venues needed).

---

## Rexive Supabase Import Mapping

When importing `catalog.csv` into the `venues` table:

| catalog column | `venues` column |
|---|---|
| `acronym` | `acronym` |
| `full_name` | `full_name` |
| `type` | `type` |
| `rank_tier` | `core_rank` |
| `website` | `website` |
| `subfield` or `domain` | `field` |
| `dblp_key` | `dblp_key` |
| `openalex_id` | `openalex_id` |
| CCF rank if present | `ccf_tier` |

**Also needed (separate migration):**
- Expand `research_area` in `supabase/migrations/004_venues_v2_seed.sql`
  beyond 16 CS slugs to all 14 domain slugs
- Add `venue_aliases` table mirroring `aliases.csv` (`venue_key`, `alias`, `normalized_alias`)

---

## Quarantine Policy

`data/venues/quarantine.csv` contains 17 rows from predatory/low-quality networks:
- Academics Conference Network
- Research Conferences India
- Clarivate CPCI product page

These are **never imported** into Rexive. Review quarterly; promote to `catalog.csv`
only if the source improves (change `source_quality` to `curated` and move the row).
