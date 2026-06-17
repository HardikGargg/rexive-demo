"""
Multi-source venue deadline refresh engine (Phase 3: trust-gated).
See docs/venue-ingestion-pipeline-plan.md ("Pipeline B - Deadline Sync").

Sources (confidence tiers):
  1. ccf_deadlines  - GitHub ccfddl/ccf-deadlines YAML (high; auto-apply)
  2. wikicfp        - WikiCFP HTML search (medium-low; auto-apply unless conflict)
  3. direct_website - proximity-aware HTML parse (low; ALWAYS quarantined)

Trust model (nothing untrusted reaches venue_events automatically):
  * Venues are matched by dblp_key first, then by an UNAMBIGUOUS acronym.
    Colliding acronyms are skipped, never guessed (fixes mis-attribution).
  * Each accepted field carries a confidence and is recorded in
    venue_field_provenance. A lower-confidence source can never overwrite a
    higher-confidence field value.
  * Anomalies (deadline drift > MAX_DEADLINE_DRIFT_DAYS, a past date that would
    overwrite a future one, an unverified venue, a low-confidence source) route
    the proposed value to venue_data_quarantine for human review instead of
    writing it live.
  * Every run is bracketed by a sync_runs row for observability.

Change notifications + reminder_jobs are still handled by the DB trigger on
venue_events.
"""

from __future__ import annotations

import os
import re
import time
import io
import zipfile
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import httpx

try:
    import yaml
except ImportError:
    yaml = None

try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None

USER_AGENT = "rexive-deadline-refresh/2.0"
RATE_LIMIT = 1.0
CCF_SUBS = ["AI", "CG", "CT", "DB", "DS", "HI", "MX", "NW", "SC", "SE"]

# ── Trust tuning ──────────────────────────────────────────────────────────────
# source -> (tier, confidence). Lower tier = higher priority.
SOURCE_META: dict[str, tuple[int, float]] = {
    "ccf_deadlines": (1, 0.95),
    "official_cfp":  (2, 0.80),
    "wikicfp":       (3, 0.55),
    "direct_website": (4, 0.30),
}
# Sources allowed to auto-apply (subject to gating/anomaly). Everything else is
# quarantined by default.
AUTO_APPLY_SOURCES = {"ccf_deadlines", "official_cfp", "wikicfp"}
MAX_DEADLINE_DRIFT_DAYS = 75   # vs the previous year's equivalent
PROVENANCE_STALE_DAYS = 60     # provenance older than this no longer blocks updates
DEADLINE_FIELDS = ("submission_deadline", "notification_date", "conference_date", "location")

DATE_PATTERNS = [
    re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b"),
    re.compile(
        r"\b(\d{1,2})\s+(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|"
        r"May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|"
        r"Nov(?:ember)?|Dec(?:ember)?)\s+(\d{4})\b",
        re.I,
    ),
]

MONTHS = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "september": 9, "oct": 10, "october": 10,
    "nov": 11, "november": 11, "dec": 12, "december": 12,
}

# Proximity-aware label keywords for the direct-website parser.
LABEL_KEYWORDS: dict[str, tuple[str, ...]] = {
    "submission_deadline": (
        "paper submission", "submission deadline", "full paper", "paper deadline",
        "submissions due", "manuscript submission", "submit your paper",
    ),
    "abstract": ("abstract deadline", "abstract submission", "abstract due"),
    "notification_date": ("notification", "acceptance notification", "author notification"),
    "camera_ready": ("camera-ready", "camera ready", "final version", "final paper"),
    "registration": ("registration deadline", "early registration"),
}
PROXIMITY_WINDOW = 90  # chars around a date to search for a label


@dataclass
class DeadlineCandidate:
    venue_id: str
    acronym: str
    year: int
    submission_deadline: Optional[str] = None
    notification_date: Optional[str] = None
    conference_date: Optional[str] = None
    location: Optional[str] = None
    source: str = ""
    raw: dict = field(default_factory=dict)

    @property
    def confidence(self) -> float:
        return SOURCE_META.get(self.source, (99, 0.0))[1]

    @property
    def tier(self) -> int:
        return SOURCE_META.get(self.source, (99, 0.0))[0]


@dataclass
class RefreshStats:
    venues_scanned: int = 0
    candidates_found: int = 0
    events_upserted: int = 0
    events_changed: int = 0
    sources_written: int = 0
    events_quarantined: int = 0
    events_rejected: int = 0
    events_skipped: int = 0
    ambiguous_acronyms: int = 0
    sync_run_id: Optional[int] = None
    errors: list[str] = field(default_factory=list)


# ── Parsing helpers ───────────────────────────────────────────────────────────
def norm_acronym(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (s or "").strip().lower())


def title_tokens(title: str) -> set[str]:
    return {norm_acronym(t) for t in re.split(r"[^A-Za-z0-9]+", title or "") if t}


def parse_iso_dt(value: Any) -> Optional[str]:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        dt = value if value.tzinfo else value.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    s = str(value).strip()
    if not s:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(s.replace("Z", ""), fmt.replace("Z", ""))
            return dt.replace(tzinfo=timezone.utc).isoformat()
        except ValueError:
            continue
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    except ValueError:
        return None


def _to_dt(value: Any) -> Optional[datetime]:
    iso = parse_iso_dt(value)
    if not iso:
        return None
    try:
        return datetime.fromisoformat(iso)
    except ValueError:
        return None


def infer_year(item: dict, fallback: int) -> int:
    for key in ("year", "conference_year"):
        if item.get(key):
            try:
                return int(item[key])
            except (TypeError, ValueError):
                pass
    date_str = item.get("date") or item.get("conference_date") or ""
    m = re.search(r"(20\d{2})", str(date_str))
    if m:
        return int(m.group(1))
    dl = parse_iso_dt(item.get("deadline") or item.get("submission_deadline"))
    if dl:
        return int(dl[:4])
    return fallback


def _client() -> httpx.Client:
    return httpx.Client(
        headers={"User-Agent": USER_AGENT, "Accept": "*/*"},
        timeout=30.0,
        follow_redirects=True,
    )


def _github_headers() -> dict:
    """Authenticated GitHub headers when a token is present (60 -> 5000 req/hr)."""
    headers = {"Accept": "application/vnd.github+json"}
    token = os.getenv("GITHUB_TOKEN") or os.getenv("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


# ── Venue loading + collision-aware indexes ───────────────────────────────────
def load_conference_venues(supabase) -> list[dict]:
    res = (
        supabase.table("venues")
        .select("id, acronym, full_name, dblp_key, openalex_id, website, domain, type, "
                "identity_status, accepts_submissions_year_round")
        .eq("type", "conference")
        .execute()
    )
    venues = res.data or []
    # Rolling venues are excluded from deadline sync entirely.
    return [v for v in venues if not v.get("accepts_submissions_year_round")]


def build_indexes(venues: list[dict]) -> tuple[dict[str, dict], dict[str, list[dict]]]:
    """dblp slug -> venue, and acronym -> [venues] (list exposes collisions)."""
    dblp_idx: dict[str, dict] = {}
    acr_idx: dict[str, list[dict]] = defaultdict(list)
    for v in venues:
        dblp = (v.get("dblp_key") or "").strip()
        if dblp:
            slug = dblp.split("/")[-1].lower()
            if slug:
                dblp_idx.setdefault(slug, v)
        acr = norm_acronym(v.get("acronym", ""))
        if acr:
            acr_idx[acr].append(v)
    return dblp_idx, acr_idx


def resolve_venue(
    dblp_idx: dict[str, dict],
    acr_idx: dict[str, list[dict]],
    *,
    dblp: Optional[str] = None,
    acronym: Optional[str] = None,
) -> tuple[Optional[dict], bool]:
    """Return (venue, ambiguous). dblp_key wins; acronym only if UNAMBIGUOUS."""
    if dblp:
        slug = dblp.strip().split("/")[-1].lower()
        if slug and slug in dblp_idx:
            return dblp_idx[slug], False
    if acronym:
        matches = acr_idx.get(norm_acronym(acronym), [])
        if len(matches) == 1:
            return matches[0], False
        if len(matches) > 1:
            return None, True  # collision: refuse to guess
    return None, False


# ── Source fetchers ───────────────────────────────────────────────────────────
def _load_ccf_items_from_zip() -> list[dict]:
    """Download ccf-deadlines repo zip once (fast; no per-file GitHub API calls)."""
    if yaml is None:
        return []
    zip_url = "https://codeload.github.com/ccfddl/ccf-deadlines/zip/refs/heads/main"
    try:
        with _client() as client:
            resp = client.get(zip_url, timeout=120)
            if resp.status_code != 200:
                return []
    except Exception:
        return []

    items: list[dict] = []
    try:
        with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
            for name in zf.namelist():
                if not (name.endswith(".yml") or name.endswith(".yaml")):
                    continue
                if "/conference/" not in name:
                    continue
                try:
                    parsed = yaml.safe_load(zf.read(name).decode("utf-8", errors="replace")) or []
                except Exception:
                    continue
                if isinstance(parsed, dict):
                    parsed = [parsed]
                items.extend(parsed)
    except Exception:
        return []
    return items


def _ccf_items_to_candidates(
    items: list[dict],
    dblp_idx: dict[str, dict],
    acr_idx: dict[str, list[dict]],
    current_year: int,
    stats: RefreshStats,
) -> list[DeadlineCandidate]:
    out: list[DeadlineCandidate] = []
    for it in items:
        title = (it.get("title") or "").strip()
        dblp = (it.get("dblp") or "").strip()
        venue, ambiguous = resolve_venue(dblp_idx, acr_idx, dblp=dblp, acronym=title)
        if ambiguous:
            stats.ambiguous_acronyms += 1
            continue
        if not venue:
            continue

        year = infer_year(it, current_year)
        if year < current_year:
            continue
        dl = parse_iso_dt(it.get("deadline"))
        if not dl:
            continue

        conf_date = parse_iso_dt(str(it.get("date"))) if it.get("date") else None
        out.append(DeadlineCandidate(
            venue_id=venue["id"],
            acronym=venue["acronym"],
            year=year,
            submission_deadline=dl,
            conference_date=conf_date,
            location=(it.get("place") or it.get("location") or "").strip() or None,
            source="ccf_deadlines",
            raw=it if isinstance(it, dict) else {"item": it},
        ))
    return out


def fetch_ccf_deadlines(dblp_idx, acr_idx, current_year: int, stats: RefreshStats) -> list[DeadlineCandidate]:
    if yaml is None:
        return []

    # Zip download is one request vs hundreds of GitHub API calls (critical without GITHUB_TOKEN).
    zip_items = _load_ccf_items_from_zip()
    if len(zip_items) >= 100:
        return _ccf_items_to_candidates(zip_items, dblp_idx, acr_idx, current_year, stats)

    out: list[DeadlineCandidate] = []
    with _client() as client:
        for sub in CCF_SUBS:
            api = f"https://api.github.com/repos/ccfddl/ccf-deadlines/contents/conference/{sub}"
            time.sleep(RATE_LIMIT)
            try:
                resp = client.get(api, headers=_github_headers())
                if resp.status_code != 200:
                    stats.errors.append(f"ccf_deadlines sub={sub}: HTTP {resp.status_code}")
                    continue
                files = resp.json()
            except Exception as exc:
                stats.errors.append(f"ccf_deadlines sub={sub}: {exc}")
                continue

            if not isinstance(files, list):
                continue

            for fi in files:
                name = fi.get("name", "")
                if not (name.endswith(".yml") or name.endswith(".yaml")):
                    continue
                url = fi.get("download_url")
                if not url:
                    continue
                time.sleep(RATE_LIMIT)
                try:
                    raw = client.get(url)
                    if raw.status_code != 200:
                        continue
                    items = yaml.safe_load(raw.text) or []
                except Exception:
                    continue

                if isinstance(items, dict):
                    items = [items]

                for it in items:
                    title = (it.get("title") or "").strip()
                    dblp = (it.get("dblp") or "").strip()
                    venue, ambiguous = resolve_venue(dblp_idx, acr_idx, dblp=dblp, acronym=title)
                    if ambiguous:
                        stats.ambiguous_acronyms += 1
                        continue
                    if not venue:
                        continue

                    year = infer_year(it, current_year)
                    if year < current_year:
                        continue
                    dl = parse_iso_dt(it.get("deadline"))
                    if not dl:
                        continue

                    conf_date = parse_iso_dt(str(it.get("date"))) if it.get("date") else None
                    out.append(DeadlineCandidate(
                        venue_id=venue["id"],
                        acronym=venue["acronym"],
                        year=year,
                        submission_deadline=dl,
                        conference_date=conf_date,
                        location=(it.get("place") or it.get("location") or "").strip() or None,
                        source="ccf_deadlines",
                        raw=it if isinstance(it, dict) else {"item": it},
                    ))
    if not out and zip_items:
        return _ccf_items_to_candidates(zip_items, dblp_idx, acr_idx, current_year, stats)
    return out


def fetch_wikicfp(venues: list[dict], covered: set[str], limit: int = 100) -> list[DeadlineCandidate]:
    if BeautifulSoup is None:
        return []

    out: list[DeadlineCandidate] = []
    current_year = datetime.now(timezone.utc).year
    scanned = 0

    with _client() as client:
        for v in venues:
            if scanned >= limit:
                break
            if v["id"] in covered:
                continue
            acronym = (v.get("acronym") or "").strip()
            acr = norm_acronym(acronym)
            if len(acr) < 3:
                continue
            scanned += 1
            time.sleep(2.0)
            try:
                resp = client.get(
                    "https://www.wikicfp.com/cfp/servlet/tool.search",
                    params={"q": acronym, "year": "f"},
                )
                if resp.status_code != 200:
                    continue
                soup = BeautifulSoup(resp.text, "html.parser")
            except Exception:
                continue

            for tr in soup.select("tr"):
                tds = tr.find_all("td")
                if len(tds) < 4:
                    continue
                title = tds[0].get_text(" ", strip=True)
                # Strict: the acronym must be a WHOLE token in the title, not a
                # substring (avoids AAAI matching WAAAI / AAAI Workshop ...).
                if acr not in title_tokens(title):
                    continue
                dl = parse_wikicfp_date(tds[3].get_text(" ", strip=True))
                if not dl:
                    continue
                year = int(dl[:4])
                if year < current_year:
                    continue
                out.append(DeadlineCandidate(
                    venue_id=v["id"],
                    acronym=acronym,
                    year=year,
                    submission_deadline=dl,
                    conference_date=parse_wikicfp_date(tds[1].get_text(" ", strip=True)),
                    location=tds[2].get_text(" ", strip=True) or None,
                    source="wikicfp",
                    raw={"title": title, "deadline": tds[3].get_text(" ", strip=True)},
                ))
                break
    return out


def parse_wikicfp_date(text: str) -> Optional[str]:
    if not text:
        return None
    text = text.strip()
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", text)
    if m:
        return parse_iso_dt(m.group(0))
    m = re.search(
        r"(\d{1,2})\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+(\d{4})",
        text, re.I,
    )
    if m:
        day, mon, year = int(m.group(1)), m.group(2).lower()[:3], int(m.group(3))
        month = MONTHS.get(mon)
        if month:
            return datetime(year, month, day, tzinfo=timezone.utc).isoformat()
    return None


def fetch_direct_website(venues: list[dict], covered: set[str], limit: int = 15) -> list[DeadlineCandidate]:
    out: list[DeadlineCandidate] = []
    current_year = datetime.now(timezone.utc).year
    tried = 0

    with _client() as client:
        for v in venues:
            if tried >= limit:
                break
            if v["id"] in covered:
                continue
            website = (v.get("website") or "").strip()
            if not website or not website.startswith("http"):
                continue
            tried += 1
            time.sleep(RATE_LIMIT)
            try:
                resp = client.get(website)
                if resp.status_code != 200:
                    continue
                text = resp.text[:200_000]
            except Exception:
                continue

            labeled = extract_labeled_dates(text, current_year)
            sub = labeled.get("submission_deadline")
            if not sub:
                continue
            out.append(DeadlineCandidate(
                venue_id=v["id"],
                acronym=v.get("acronym", ""),
                year=int(sub[:4]),
                submission_deadline=sub,
                notification_date=labeled.get("notification_date"),
                source="direct_website",
                raw={"website": website, "labeled": labeled},
            ))
    return out


def _scan_dates(text: str, current_year: int) -> list[tuple[int, datetime]]:
    """Return [(char_start, datetime)] for every parseable, current-or-future date."""
    out: list[tuple[int, datetime]] = []
    for pat in DATE_PATTERNS:
        for m in pat.finditer(text):
            try:
                if pat.pattern.startswith(r"\b(\d{4})"):
                    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
                else:
                    d = int(m.group(1)); mo = MONTHS.get(m.group(2).lower()[:3]); y = int(m.group(3))
                    if not mo:
                        continue
                dt = datetime(y, mo, d, tzinfo=timezone.utc)
            except (ValueError, TypeError):
                continue
            if dt.year >= current_year:
                out.append((m.start(), dt))
    return out


def extract_labeled_dates(text: str, current_year: int) -> dict[str, str]:
    """Proximity-aware extraction using keyword-centric assignment: each deadline
    label keyword is bound to its NEAREST following date (allowing a small
    look-back). This avoids the symmetric-window bug where a date inherits a
    neighbouring item's label. Submission prefers full-paper/submission labels
    over abstract, and never just picks the earliest/latest date on the page."""
    lowered = text.lower()
    dates = _scan_dates(text, current_year)
    if not dates:
        return {}

    found: dict[str, list[datetime]] = defaultdict(list)
    for field_name, kws in LABEL_KEYWORDS.items():
        for k in kws:
            pos = 0
            while True:
                idx = lowered.find(k, pos)
                if idx == -1:
                    break
                pos = idx + len(k)
                kw_end = idx + len(k)
                best: Optional[datetime] = None
                best_dist: Optional[int] = None
                for ds, dt in dates:
                    dist = ds - kw_end           # >0: date after the label (normal)
                    if -20 <= dist <= PROXIMITY_WINDOW:
                        adist = abs(dist)
                        if best_dist is None or adist < best_dist:
                            best, best_dist = dt, adist
                if best is not None:
                    found[field_name].append(best)

    now = datetime.now(timezone.utc)
    out: dict[str, str] = {}

    sub_dates = [d for d in found.get("submission_deadline", []) if d > now]
    if not sub_dates:
        # Fall back to an abstract date only if no full-paper/submission label
        # was found at all - better a flagged abstract than nothing (quarantined).
        sub_dates = [d for d in found.get("abstract", []) if d > now]
    if sub_dates:
        out["submission_deadline"] = min(sub_dates).isoformat()

    notif = [d for d in found.get("notification_date", []) if d > now]
    if notif:
        out["notification_date"] = min(notif).isoformat()
    return out


# ── Decision: gate / anomaly / apply / quarantine ─────────────────────────────
def dedupe_candidates(candidates: list[DeadlineCandidate]) -> list[DeadlineCandidate]:
    """Keep the highest-confidence candidate per (venue_id, year)."""
    best: dict[tuple[str, int], DeadlineCandidate] = {}
    for c in candidates:
        if not c.submission_deadline:
            continue
        key = (c.venue_id, c.year)
        cur = best.get(key)
        if cur is None or c.confidence > cur.confidence or (
            c.confidence == cur.confidence and c.tier < cur.tier
        ):
            best[key] = c
    return list(best.values())


def get_existing_event(supabase, venue_id: str, year: int) -> Optional[dict]:
    res = (
        supabase.table("venue_events").select("*")
        .eq("venue_id", venue_id).eq("year", year).maybe_single().execute()
    )
    return res.data if res and res.data else None


def get_field_provenance(supabase, venue_id: str, year: int, field_name: str) -> Optional[dict]:
    res = (
        supabase.table("venue_field_provenance")
        .select("confidence, applied_at, parsed_value")
        .eq("venue_id", venue_id).eq("event_year", year).eq("field_name", field_name)
        .maybe_single().execute()
    )
    return res.data if res and res.data else None


def detect_anomaly(existing: Optional[dict], prev: Optional[dict],
                   c: DeadlineCandidate, now: datetime) -> tuple[Optional[str], str]:
    """Returns (action, reason). action is 'reject' | 'quarantine' | None."""
    new_dt = _to_dt(c.submission_deadline)
    if new_dt is None:
        return None, ""

    if existing:
        ex_dt = _to_dt(existing.get("submission_deadline"))
        if new_dt < now and ex_dt and ex_dt > now:
            return "reject", "past_date_would_overwrite_future"

    if prev:
        prev_dt = _to_dt(prev.get("submission_deadline"))
        if prev_dt:
            expected = prev_dt + timedelta(days=365)
            drift = abs((new_dt - expected).days)
            if drift > MAX_DEADLINE_DRIFT_DAYS:
                return "quarantine", f"drift_{drift}d_vs_prev_year"
    return None, ""


def _provenance_blocks(prov: Optional[dict], c: DeadlineCandidate, now: datetime) -> bool:
    """True if existing higher-confidence, non-stale provenance should block."""
    if not prov:
        return False
    applied = _to_dt(prov.get("applied_at"))
    stale = applied is None or applied < now - timedelta(days=PROVENANCE_STALE_DAYS)
    if stale:
        return False
    if prov.get("parsed_value") == c.submission_deadline:
        return False  # same value, no conflict
    return c.confidence < float(prov.get("confidence") or 0.0)


def quarantine_field(supabase, c: DeadlineCandidate, field_name: str, proposed: Optional[str],
                     current: Optional[str], reason: str, run_id: Optional[int]) -> None:
    if proposed is None:
        return
    existing = (
        supabase.table("venue_data_quarantine").select("id")
        .eq("venue_id", c.venue_id).eq("event_year", c.year)
        .eq("field_name", field_name).eq("status", "pending").execute()
    )
    payload = {
        "venue_id": c.venue_id, "event_year": c.year, "field_name": field_name,
        "proposed_value": str(proposed), "current_value": (str(current) if current else None),
        "source": c.source, "confidence": c.confidence, "reason": reason,
        "status": "pending", "sync_run_id": run_id,
    }
    if existing.data:
        supabase.table("venue_data_quarantine").update(payload).eq("id", existing.data[0]["id"]).execute()
    else:
        supabase.table("venue_data_quarantine").insert(payload).execute()


def write_field_provenance(supabase, c: DeadlineCandidate, field_name: str,
                           value: str, snapshot_id: Optional[int], run_id: Optional[int]) -> None:
    existing = (
        supabase.table("venue_field_provenance").select("id")
        .eq("venue_id", c.venue_id).eq("event_year", c.year).eq("field_name", field_name)
        .execute()
    )
    now = datetime.now(timezone.utc).isoformat()
    payload = {
        "venue_id": c.venue_id, "event_year": c.year, "field_name": field_name,
        "source": c.source, "confidence": c.confidence, "parsed_value": value,
        "raw_snapshot_id": snapshot_id, "observed_at": now, "applied_at": now,
    }
    if existing.data:
        supabase.table("venue_field_provenance").update(payload).eq("id", existing.data[0]["id"]).execute()
    else:
        supabase.table("venue_field_provenance").insert(payload).execute()


def store_snapshot(supabase, c: DeadlineCandidate, run_id: Optional[int]) -> Optional[int]:
    try:
        res = supabase.table("venue_raw_snapshots").insert({
            "venue_id": c.venue_id, "sync_run_id": run_id, "source": c.source,
            "raw_data": c.raw,
        }).execute()
        return res.data[0]["id"] if res.data else None
    except Exception:
        return None


def apply_candidate(supabase, c: DeadlineCandidate, existing: Optional[dict],
                    run_id: Optional[int], stats: RefreshStats) -> None:
    payload = {
        "venue_id": c.venue_id, "year": c.year,
        "submission_deadline": c.submission_deadline,
        "notification_date": c.notification_date,
        "conference_date": c.conference_date,
        "location": c.location,
    }
    changed = True
    if existing:
        changed = any(payload.get(f) != existing.get(f) for f in DEADLINE_FIELDS)
        if not changed:
            stats.events_skipped += 1
            return
        supabase.table("venue_events").update(payload).eq("id", existing["id"]).execute()
    else:
        supabase.table("venue_events").insert(payload).execute()

    snapshot_id = store_snapshot(supabase, c, run_id)
    for f in DEADLINE_FIELDS:
        val = payload.get(f)
        if val is not None:
            write_field_provenance(supabase, c, f, str(val), snapshot_id, run_id)

    # Keep the legacy raw-audit table populated for backward compatibility.
    try:
        supabase.table("venue_deadline_sources").upsert({
            "venue_id": c.venue_id, "source": c.source, "raw_data": c.raw,
            "fetched_at": datetime.now(timezone.utc).isoformat(),
        }, on_conflict="venue_id,source").execute()
    except Exception:
        pass

    stats.events_upserted += 1
    stats.sources_written += 1
    if changed:
        stats.events_changed += 1


def process_candidate(supabase, c: DeadlineCandidate, venue: dict, run_id: Optional[int],
                      stats: RefreshStats, *, require_verified: bool) -> None:
    now = datetime.now(timezone.utc)
    existing = get_existing_event(supabase, c.venue_id, c.year)
    prev = get_existing_event(supabase, c.venue_id, c.year - 1)

    # 1. Identity gate: unverified venues never auto-apply.
    if require_verified and venue.get("identity_status") != "verified":
        quarantine_field(supabase, c, "submission_deadline", c.submission_deadline,
                         existing.get("submission_deadline") if existing else None,
                         "unverified_venue", run_id)
        stats.events_quarantined += 1
        return

    # 2. Low-confidence source -> quarantine by default (e.g. direct_website).
    if c.source not in AUTO_APPLY_SOURCES:
        quarantine_field(supabase, c, "submission_deadline", c.submission_deadline,
                         existing.get("submission_deadline") if existing else None,
                         f"low_confidence_source:{c.source}", run_id)
        stats.events_quarantined += 1
        return

    # 3. Anomaly detection.
    action, reason = detect_anomaly(existing, prev, c, now)
    if action == "reject":
        stats.events_rejected += 1
        return
    if action == "quarantine":
        quarantine_field(supabase, c, "submission_deadline", c.submission_deadline,
                         existing.get("submission_deadline") if existing else None, reason, run_id)
        stats.events_quarantined += 1
        return

    # 4. Trust gating: a lower-confidence source cannot overwrite a stronger value.
    prov = get_field_provenance(supabase, c.venue_id, c.year, "submission_deadline")
    if _provenance_blocks(prov, c, now):
        quarantine_field(supabase, c, "submission_deadline", c.submission_deadline,
                         prov.get("parsed_value") if prov else None,
                         f"lower_confidence_conflict:{c.confidence}<{prov.get('confidence')}", run_id)
        stats.events_quarantined += 1
        return

    # 5. Apply.
    apply_candidate(supabase, c, existing, run_id, stats)


# ── Sync-run bookkeeping ──────────────────────────────────────────────────────
def _start_sync_run(supabase) -> Optional[int]:
    try:
        res = supabase.table("sync_runs").insert(
            {"pipeline": "deadline", "source": "multi", "status": "running"}
        ).execute()
        return res.data[0]["id"] if res.data else None
    except Exception:
        return None


def _finish_sync_run(supabase, run_id: Optional[int], status: str, stats: RefreshStats) -> None:
    if run_id is None:
        return
    try:
        supabase.table("sync_runs").update({
            "status": status,
            "finished_at": datetime.now(timezone.utc).isoformat(),
            "records_scanned": stats.venues_scanned,
            "records_applied": stats.events_upserted,
            "records_quarantined": stats.events_quarantined,
            "records_rejected": stats.events_rejected,
            "errors": stats.errors[:50],
            "stats": {
                "candidates_found": stats.candidates_found,
                "events_changed": stats.events_changed,
                "events_skipped": stats.events_skipped,
                "ambiguous_acronyms": stats.ambiguous_acronyms,
            },
        }).eq("id", run_id).execute()
    except Exception:
        pass


def run_all(
    supabase,
    *,
    wikicfp_limit: int = 100,
    direct_limit: int = 15,
    skip_wikicfp: bool = False,
    skip_direct: bool = False,
    require_verified: bool = True,
) -> RefreshStats:
    stats = RefreshStats()
    current_year = datetime.now(timezone.utc).year
    run_id = _start_sync_run(supabase)
    stats.sync_run_id = run_id

    try:
        venues = load_conference_venues(supabase)
        stats.venues_scanned = len(venues)
        venue_by_id = {v["id"]: v for v in venues}
        dblp_idx, acr_idx = build_indexes(venues)

        candidates: list[DeadlineCandidate] = []

        try:
            candidates.extend(fetch_ccf_deadlines(dblp_idx, acr_idx, current_year, stats))
        except Exception as exc:
            stats.errors.append(f"ccf_deadlines: {exc}")

        covered = {c.venue_id for c in candidates}

        if not skip_wikicfp:
            try:
                candidates.extend(fetch_wikicfp(venues, covered, limit=wikicfp_limit))
            except Exception as exc:
                stats.errors.append(f"wikicfp: {exc}")

        if not skip_direct:
            try:
                candidates.extend(fetch_direct_website(venues, covered, limit=direct_limit))
            except Exception as exc:
                stats.errors.append(f"direct_website: {exc}")

        merged = dedupe_candidates(candidates)
        stats.candidates_found = len(merged)

        for c in merged:
            venue = venue_by_id.get(c.venue_id)
            if not venue:
                continue
            try:
                process_candidate(supabase, c, venue, run_id, stats, require_verified=require_verified)
            except Exception as exc:
                stats.errors.append(f"{c.acronym}/{c.year}: {exc}")

        _finish_sync_run(supabase, run_id, "success", stats)
    except Exception as exc:
        stats.errors.append(str(exc))
        _finish_sync_run(supabase, run_id, "failed", stats)
        raise

    return stats
