# Database Cleanup Plan — CS/ECE Scope Only

> **Goal:** Remove all venues, fellowships, and grants from production Postgres (and
> offline source files) that are **not** related to Computer Science (CS) or
> Electrical & Computer Engineering (ECE).  
> **Audience:** Implementing agent. Follow phases in order; do not skip dry-run.

---

## 1. Context & Motivation

Rexive was expanded beyond its core audience via scripts like
`scripts/add_non_cs_top_venues.py` and `scripts/generate_global_field_venues.py`.
The offline catalog currently contains **1,714 venues**, of which only **~1,057**
(~62%) are `computer_science`. The remaining **~657** span 13 other catalog domains
(medicine, life sciences, business, etc.).

Grants and fellowships live in a **single table** (`fellowships`) distinguished by
the `category` column (`Fellowship`, `Grant`, `Travel Grant`, `Award`,
`Scholarship`). There is no separate grants table.

Product scope going forward: **CS + ECE only**.

---

## 2. Definitions — What to KEEP vs DELETE

### 2.1 Keep rules (any one is sufficient)

| Entity | Keep if… |
|--------|----------|
| **Venue** | `venues.domain = 'computer_science'` |
| **Venue** | Has any `venue_labels` row whose `taxonomy_label.slug` starts with `cs.` |
| **Venue** | `venues.domain = 'engineering'` **AND** passes ECE keyword gate (§2.2) |
| **Venue** | Has `venue_labels` row with slug `eng.electrical` |
| **Venue** | Has non-null `ccf_tier` in (`A`, `B`, `C`) — CCF list is CS-only; treat as keep even if `domain` is wrong |
| **Fellowship/Grant** | Has any `fellowship_labels` row whose slug starts with `cs.` or equals `eng.electrical` |
| **Fellowship/Grant** | `fellowships.domain` (case-insensitive) matches CS/ECE patterns (§2.3) |
| **Fellowship/Grant** | Text classification of `name + description + funder + ecosystem` matches CS/ECE patterns (§2.3) |

### 2.2 ECE keyword gate (engineering venues)

Apply only when `domain = 'engineering'`. Match against concatenated
`acronym + full_name + field + website` (case-insensitive).

**Keep keywords (any match → keep):**
```
electrical, electronics, electronic, communication, communications, telecom,
signal processing, VLSI, circuit, circuits, microelectronics, photonics, optics,
antenna, microwave, radar, embedded, FPGA, ASIC, power electronics, solid-state,
semiconductor, nanoelectronics, computer engineering, ECE, EE, ICC, Globecom,
IECON, ECOC, ISCAS, DAC (design automation), ISSCC, VLSI, EDOC
```

**Exclude keywords (match without a keep keyword → delete):**
```
mechanical, mechatronics, civil, structural, biomedical, medicine, robotics,
aerospace, materials, composites, construction, chemical, environmental energy
(without electrical/EE context), applied energy (journal)
```

Venues matching **both** keep and exclude lists → route to **manual review CSV**
(do not auto-delete).

### 2.3 Fellowship/Grant text patterns

**Keep if `domain` or `ecosystem` contains (case-insensitive):**
```
computer science, computing, software, artificial intelligence, machine learning,
data science, cybersecurity, information technology, electrical engineering,
electronics, ECE, computer engineering, IEEE, NSF CISE, NSF ECCS
```

**Delete if clearly another field** (and no CS/ECE signal above):
```
medicine, clinical, oncology, biology, genomics, agriculture, law, humanities,
economics, finance, sociology, psychology, education (unless edtech/CS education)
```

**Grants.gov rows** (`data_source = 'grants_gov_api'`) often have **null `domain`**.
Classify from `name + description` using the same patterns. Default to **delete**
if no CS/ECE signal (most federal grants are not Rexive-relevant).

### 2.4 Explicit DELETE

Everything that fails all keep rules in §2.1. In particular, delete all venues
where `domain` is one of:

```
medicine, life_sciences, physical_sciences, business_economics,
management_logistics, social_sciences, humanities_arts, law,
environmental_earth, agriculture_food, education, multidisciplinary
```

…and engineering venues that fail the ECE gate.

---

## 3. Affected Database Objects

### 3.1 Primary tables (rows deleted)

| Table | Notes |
|-------|-------|
| `venues` | Parent row; triggers cascade to most child tables |
| `fellowships` | Includes grants (`category = 'Grant'`) |

### 3.2 Child tables — auto-cascade on venue delete

These have `ON DELETE CASCADE` from `venues.id` — no manual delete needed:

- `venue_events`
- `user_follows`
- `venue_labels`
- `venue_aliases`
- `venue_research_area`
- `venue_deadline_sources` (migration 010)
- `venue_updates_log`
- `venue_field_provenance`
- `venue_data_quarantine`
- `venue_anchor_proposals`
- `paper_venue`

### 3.3 Child tables — auto-cascade on fellowship delete

- `fellowship_labels`
- `user_fellowship_follows`

### 3.4 Manual cleanup required (no FK cascade)

| Table | Action |
|-------|--------|
| `reminder_jobs` | Delete where `item_type = 'venue'` and `item_id` not in surviving venue UUIDs; same for `item_type = 'fellowship'` |
| `venue_raw_snapshots` | `venue_id` is `ON DELETE SET NULL` — optional: delete orphaned snapshots where `venue_id IS NULL` and older than cleanup run |
| `paper` | Delete papers with **zero** remaining `paper_venue` links (orphans after venue purge) |
| `notification` | Messages are free-text (no item FK). Optional: no action, or delete unread `VenueUpdate` / `FellowshipUpdate` notifications older than N days |

### 3.5 Tables NOT to touch

- `taxonomy_domain`, `taxonomy_label` — keep full taxonomy for future use
- `user_interests` — users may still pick any label; no forced cleanup
- `users`, `profile`, `sync_runs` — preserve run history
- `research_area` — reference taxonomy; do not delete rows

---

## 4. Offline Source Files (prevent re-import)

After DB cleanup, prune these so a future `import_venue_catalog.py` run does not
reintroduce deleted venues:

| File | Action |
|------|--------|
| `data/venues/catalog.csv` | Remove rows failing keep rules; expect ~1,057 CS + ~10–20 ECE |
| `data/venues/aliases.csv` | Remove aliases whose `venue_key` no longer exists in catalog |
| `data/venues/quarantine.csv` | Remove non-CS/ECE rows |
| `conferences_database.csv` | Remove non-CS/ECE rows (legacy source) |
| `scripts/data/global_field_venues.csv` | Delete file or replace with CS/ECE-only subset |

**Do not delete** `data/venues/domains.csv` — it documents the full taxonomy.

---

## 5. Implementation — Script to Create

Create **`scripts/prune_non_cs_ece.py`** with the following interface:

```bash
# Phase A: audit only (writes CSVs, no DB writes)
python scripts/prune_non_cs_ece.py --dry-run

# Phase B: export backup before delete
python scripts/prune_non_cs_ece.py --export backups/prune_2026-06-17/

# Phase C: execute DB + file cleanup
python scripts/prune_non_cs_ece.py --execute

# Optional filters
python scripts/prune_non_cs_ece.py --dry-run --entity venues
python scripts/prune_non_cs_ece.py --dry-run --entity fellowships
```

### 5.1 Environment

Reuse existing script conventions:

```python
SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_SERVICE_ROLE_KEY"]  # or SUPABASE_SERVICE_KEY — match other scripts
```

Load from `server/.env` via `python-dotenv` (see `scripts/import-fellowships.py`).

### 5.2 `--dry-run` output files

Write to `data/cleanup/` (create dir):

| File | Contents |
|------|----------|
| `venues_keep.csv` | Surviving venues with reason column |
| `venues_delete.csv` | Venues to delete with reason |
| `venues_review.csv` | Borderline engineering venues |
| `fellowships_keep.csv` | Surviving fellowships/grants |
| `fellowships_delete.csv` | To delete |
| `fellowships_review.csv` | Borderline |
| `summary.json` | Counts per domain, per entity, orphan estimates |

Print summary to stdout:

```
Venues:    keep=1075  delete=639  review=12
Fellowships: keep=85  delete=412  review=8
Papers (orphan after venue delete): ~N
User follows affected: ~N venues, ~N fellowships
```

### 5.3 Classification function (shared logic)

Implement a single module or functions:

```python
def classify_venue(row: dict, label_slugs: set[str]) -> Literal["keep", "delete", "review"]:
    ...

def classify_fellowship(row: dict, label_slugs: set[str]) -> Literal["keep", "delete", "review"]:
    ...
```

Load taxonomy label slugs per entity via joins:

```sql
-- venue labels
SELECT v.id, array_agg(tl.slug) AS slugs
FROM venues v
LEFT JOIN venue_labels vl ON vl.venue_id = v.id
LEFT JOIN taxonomy_label tl ON tl.id = vl.label_id
GROUP BY v.id;

-- fellowship labels (same pattern)
```

### 5.4 `--export` backup

For each entity marked delete, dump full row + child counts to JSON:

```
backups/prune_2026-06-17/
  venues_delete.json
  fellowships_delete.json
  manifest.json   # counts, timestamp, git sha
```

Use Supabase client or direct SQL via `psycopg2` if available.

### 5.5 `--execute` order (critical)

Run inside a **single Postgres transaction** if using direct SQL; if using
Supabase REST, delete in this order:

1. **Pre-clean reminders** (avoid orphaned jobs):
   ```sql
   DELETE FROM reminder_jobs
   WHERE (item_type = 'venue' AND item_id::uuid NOT IN (SELECT id FROM venues WHERE <keep_predicate>))
      OR (item_type = 'fellowship' AND item_id NOT IN (SELECT id FROM fellowships WHERE <keep_predicate>));
   ```
   Note: `item_id` is TEXT; cast carefully.

2. **Delete fellowships** (batch by id, 100–500 per request):
   ```python
   supabase.table("fellowships").delete().in_("id", batch).execute()
   ```

3. **Delete venues** (batch by id):
   ```python
   supabase.table("venues").delete().in_("id", batch).execute()
   ```
   Cascades handle events, follows, labels, trust substrate rows, etc.

4. **Delete orphan papers**:
   ```sql
   DELETE FROM paper p
   WHERE NOT EXISTS (SELECT 1 FROM paper_venue pv WHERE pv.paper_id = p.paper_id);
   ```

5. **Prune offline CSVs** (rewrite files from keep lists).

6. **Log sync run** (optional but recommended):
   ```python
   supabase.table("sync_runs").insert({
       "pipeline": "cleanup",
       "source": "prune_non_cs_ece",
       "status": "success",
       "records_scanned": total,
       "records_applied": deleted_count,
       "stats": summary_json,
   }).execute()
   ```

### 5.6 Batch delete pattern (Supabase)

PostgREST `.in_()` has URL length limits. Batch deletes:

```python
BATCH = 200
for i in range(0, len(ids_to_delete), BATCH):
    batch = ids_to_delete[i:i+BATCH]
    supabase.table("venues").delete().in_("id", batch).execute()
```

---

## 6. Pre-Flight Checklist (operator)

- [ ] Take Supabase backup (Dashboard → Database → Backups, or `pg_dump`)
- [ ] Confirm migrations through `014_trust_substrate.sql` are applied
- [ ] Run `--dry-run` and review `venues_review.csv` / `fellowships_review.csv`
- [ ] Human approves review CSV (move rows to keep or delete lists)
- [ ] Run `--export` before `--execute`
- [ ] Run `--execute` during low-traffic window
- [ ] Verify counts (§7)

---

## 7. Post-Cleanup Verification

Run these SQL checks after `--execute`:

```sql
-- No non-CS domains should remain (except engineering/ECE)
SELECT domain, count(*) FROM venues GROUP BY domain ORDER BY count DESC;

-- Expect: computer_science (~1057), engineering (~10-20 ECE), possibly 0 others

SELECT count(*) FROM venues
WHERE domain NOT IN ('computer_science', 'engineering');
-- expect 0

SELECT count(*) FROM venues v
WHERE v.domain = 'engineering'
  AND NOT EXISTS (
    SELECT 1 FROM venue_labels vl
    JOIN taxonomy_label tl ON tl.id = vl.label_id
    WHERE vl.venue_id = v.id AND tl.slug = 'eng.electrical'
  );
-- manually verify remaining engineering rows are ECE

SELECT category, count(*) FROM fellowships GROUP BY category;

SELECT count(*) FROM paper p
WHERE NOT EXISTS (SELECT 1 FROM paper_venue pv WHERE pv.paper_id = p.paper_id);
-- expect 0

SELECT count(*) FROM reminder_jobs rj
WHERE rj.item_type = 'venue'
  AND NOT EXISTS (SELECT 1 FROM venues v WHERE v.id::text = rj.item_id);
-- expect 0
```

API smoke tests:

```bash
curl "$API/api/v1/venues?limit=5"           # only CS/ECE venues
curl "$API/api/v1/fellowships?limit=5"      # only CS/ECE grants/fellowships
curl "$API/api/v1/taxonomy/tree"            # unchanged (full taxonomy)
```

---

## 8. Follow-Up Tasks (separate from purge script)

These prevent regression but are **out of scope** for the purge script itself:

| Task | File(s) | Action |
|------|---------|--------|
| Disable non-CS venue generators | `scripts/add_non_cs_top_venues.py`, `scripts/generate_global_field_venues.py` | Add deprecation warning + `sys.exit(1)` or move to `scripts/archive/` |
| Fix taxonomy assignment | `scripts/assign_taxonomy_labels.py` | Currently assigns wrong labels to non-CS venues; after purge, re-run for CS/ECE only |
| Tighten grants refresh | `scripts/refresh-grants-gov.py` | Add CS/ECE keyword filter before upsert; set `domain` column on insert |
| Anchor pass scope | `scripts/anchor_venues.py` | Already supports `--domain cs`; document as default |
| Deadline refresh scope | `server/deadline_refresh.py` | Verify it only loads CS/ECE venues (check query filter on `domain`) |
| Frontend | No change required | Browse pages already list DB contents |

---

## 9. Edge Cases & Decisions for Review CSV

| Case | Recommendation |
|------|------------------|
| IEEE venue in `engineering` domain (e.g. ICC, Globecom) | **Keep** — ECE keyword match |
| IEEE ICRA (robotics) | **Delete** — not CS/ECE core |
| IEEE TNNLS / ToC (journals) | **Keep** — `computer_science` domain or CCF A-tier |
| `multidisciplinary` venues (Nature, Science, PNAS) | **Delete** — not CS/ECE specific |
| `bio.bioinformatics` fellowships | **Delete** unless description explicitly CS methods |
| User follows deleted venue | Cascade removes follow; user sees empty follow — acceptable |
| User interests include `med.*` labels | Keep user data; feed will simply have fewer matches |

---

## 10. Expected Outcome

| Metric | Before (approx) | After (approx) |
|--------|-----------------|----------------|
| Venues | 1,714 | ~1,070–1,090 |
| Non-CS venue domains | 13 | 0 (plus ECE engineering only) |
| Fellowships + grants | varies | CS/ECE subset only |
| `catalog.csv` rows | 1,714 | ~1,070–1,090 |

---

## 11. Acceptance Criteria

1. `--dry-run` produces review CSVs and `summary.json` with no script errors.
2. Operator signs off on review CSV rows.
3. `--execute` completes without FK violations.
4. Post-cleanup SQL (§7) passes all expect-0 queries.
5. Offline catalog files contain only kept rows.
6. No non-CS/ECE venue appears in `/api/v1/venues` or discovery feed.
7. Backup JSON exists under `backups/prune_<date>/` before execute.

---

## 12. Reference — Key Schema Locations

| Concern | Location |
|---------|----------|
| Venue domain column | `supabase/migrations/009_venues_extended.sql` |
| Taxonomy labels | `supabase/migrations/013_taxonomy_labels.sql` |
| Trust substrate (cascade on venue delete) | `supabase/migrations/014_trust_substrate.sql` |
| Fellowships schema | `supabase/migrations/005_fellowships.sql` |
| Catalog domain mapping | `scripts/normalize_venue_catalog.py` → `DOMAINS_TAXONOMY` |
| Non-CS import source | `scripts/add_non_cs_top_venues.py` |
| Venue import | `scripts/import_venue_catalog.py` |
| Fellowship import | `scripts/import-fellowships.py` |
| Grants.gov refresh | `scripts/refresh-grants-gov.py` |

---

## 13. Guiding Principle

**When in doubt, delete.** Rexive's scope is CS/ECE. Borderline rows go to
`venues_review.csv` / `fellowships_review.csv` for human decision — never
auto-keep ambiguous non-CS content.
