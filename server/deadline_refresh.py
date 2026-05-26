"""
Multi-source venue deadline refresh engine.

Sources (priority order):
  1. ccf_deadlines  – GitHub ccfddl/ccf-deadlines YAML (CS conferences)
  2. wikicfp        – WikiCFP HTML search (fallback for conferences)
  3. direct_website   – Regex date extraction from venue.website (last resort)

Results upserted into venue_events; raw payloads stored in venue_deadline_sources.
Change notifications + reminder_jobs are handled by the DB trigger on venue_events.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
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

USER_AGENT = "rexive-deadline-refresh/1.0"
RATE_LIMIT = 1.0
CCF_SUBS = ["AI", "CG", "CT", "DB", "DS", "HI", "MX", "NW", "SC", "SE"]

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


@dataclass
class RefreshStats:
    venues_scanned: int = 0
    candidates_found: int = 0
    events_upserted: int = 0
    events_changed: int = 0
    sources_written: int = 0
    errors: list[str] = field(default_factory=list)


def norm_acronym(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (s or "").strip().lower())


def parse_iso_dt(value: Any) -> Optional[str]:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        dt = value if value.tzinfo else value.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    s = str(value).strip()
    if not s:
        return None
    for fmt in (
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M:%SZ",
        "%Y-%m-%d",
    ):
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


def load_conference_venues(supabase) -> list[dict]:
    res = (
        supabase.table("venues")
        .select("id, acronym, full_name, dblp_key, website, domain, type, accepts_submissions_year_round")
        .eq("type", "conference")
        .execute()
    )
    venues = res.data or []
    return [
        v for v in venues
        if not v.get("accepts_submissions_year_round")
    ]


def build_acronym_index(venues: list[dict]) -> dict[str, dict]:
    idx: dict[str, dict] = {}
    for v in venues:
        key = norm_acronym(v.get("acronym", ""))
        if key and key not in idx:
            idx[key] = v
        dblp = (v.get("dblp_key") or "").strip()
        if dblp:
            slug = dblp.split("/")[-1].lower()
            if slug and slug not in idx:
                idx[slug] = v
    return idx


def fetch_ccf_deadlines(index: dict[str, dict], current_year: int) -> list[DeadlineCandidate]:
    if yaml is None:
        return []

    out: list[DeadlineCandidate] = []
    with _client() as client:
        for sub in CCF_SUBS:
            api = f"https://api.github.com/repos/ccfddl/ccf-deadlines/contents/conference/{sub}"
            time.sleep(RATE_LIMIT)
            try:
                resp = client.get(api)
                if resp.status_code != 200:
                    continue
                files = resp.json()
            except Exception:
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
                    if not title:
                        continue
                    venue = index.get(norm_acronym(title))
                    if not venue:
                        dblp = (it.get("dblp") or "").strip().lower()
                        if dblp:
                            venue = index.get(dblp.split("/")[-1])
                    if not venue:
                        continue

                    year = infer_year(it, current_year)
                    if year < current_year:
                        continue

                    dl = parse_iso_dt(it.get("deadline"))
                    if not dl:
                        continue

                    conf_date = None
                    date_label = it.get("date")
                    if date_label:
                        conf_date = parse_iso_dt(str(date_label)) or None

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


def fetch_wikicfp(index: dict[str, dict], limit: int = 150) -> list[DeadlineCandidate]:
    if BeautifulSoup is None:
        return []

    out: list[DeadlineCandidate] = []
    current_year = datetime.now(timezone.utc).year
    scanned = 0

    with _client() as client:
        for key, venue in index.items():
            if scanned >= limit:
                break
            if len(key) < 3:
                continue
            acronym = venue.get("acronym") or key
            time.sleep(2.0)
            try:
                resp = client.get(
                    "http://www.wikicfp.com/cfp/servlet/tool.search",
                    params={"q": acronym, "year": "f"},
                )
                if resp.status_code != 200:
                    continue
                soup = BeautifulSoup(resp.text, "html.parser")
            except Exception:
                continue

            scanned += 1
            rows = soup.select("tr")
            for tr in rows:
                tds = tr.find_all("td")
                if len(tds) < 4:
                    continue
                title = tds[0].get_text(" ", strip=True)
                if norm_acronym(acronym) not in norm_acronym(title):
                    continue
                when = tds[1].get_text(" ", strip=True)
                where = tds[2].get_text(" ", strip=True)
                deadline_text = tds[3].get_text(" ", strip=True)
                dl = parse_wikicfp_date(deadline_text)
                if not dl:
                    continue
                year = int(dl[:4])
                if year < current_year:
                    continue
                out.append(DeadlineCandidate(
                    venue_id=venue["id"],
                    acronym=acronym,
                    year=year,
                    submission_deadline=dl,
                    conference_date=parse_wikicfp_date(when),
                    location=where or None,
                    source="wikicfp",
                    raw={"title": title, "when": when, "where": where, "deadline": deadline_text},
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
        text,
        re.I,
    )
    if m:
        day, mon, year = int(m.group(1)), m.group(2).lower()[:3], int(m.group(3))
        month = MONTHS.get(mon[:3])
        if month:
            return datetime(year, month, day, tzinfo=timezone.utc).isoformat()
    return None


def fetch_direct_website(venues: list[dict], already: set[str], limit: int = 20) -> list[DeadlineCandidate]:
    out: list[DeadlineCandidate] = []
    current_year = datetime.now(timezone.utc).year
    tried = 0

    with _client() as client:
        for v in venues:
            if tried >= limit:
                break
            if v["id"] in already:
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

            dl = extract_deadline_from_html(text, current_year)
            if not dl:
                continue
            out.append(DeadlineCandidate(
                venue_id=v["id"],
                acronym=v.get("acronym", ""),
                year=int(dl[:4]),
                submission_deadline=dl,
                source="direct_website",
                raw={"website": website, "snippet": text[:500]},
            ))
    return out


def extract_deadline_from_html(text: str, current_year: int) -> Optional[str]:
    lowered = text.lower()
    keywords = ("deadline", "submission due", "submit by", "abstract deadline", "full paper")
    if not any(k in lowered for k in keywords):
        return None

    candidates: list[datetime] = []
    for pat in DATE_PATTERNS:
        for m in pat.finditer(text):
            try:
                if pat.pattern.startswith(r"\b(\d{4})"):
                    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
                    candidates.append(datetime(y, mo, d, tzinfo=timezone.utc))
                else:
                    d, mon, y = int(m.group(1)), m.group(2).lower(), int(m.group(3))
                    mo = MONTHS.get(mon[:3]) or MONTHS.get(mon)
                    if mo:
                        candidates.append(datetime(y, mo, d, tzinfo=timezone.utc))
            except (ValueError, TypeError):
                continue

    future = [dt for dt in candidates if dt.year >= current_year and dt > datetime.now(timezone.utc)]
    if not future:
        return None
    future.sort()
    return future[0].isoformat()


def dedupe_candidates(candidates: list[DeadlineCandidate]) -> list[DeadlineCandidate]:
    """Keep highest-priority source per (venue_id, year)."""
    priority = {"ccf_deadlines": 0, "wikicfp": 1, "direct_website": 2}
    best: dict[tuple[str, int], DeadlineCandidate] = {}
    for c in candidates:
        if not c.submission_deadline:
            continue
        key = (c.venue_id, c.year)
        existing = best.get(key)
        if not existing or priority.get(c.source, 99) < priority.get(existing.source, 99):
            best[key] = c
    return list(best.values())


def get_existing_event(supabase, venue_id: str, year: int) -> Optional[dict]:
    res = (
        supabase.table("venue_events")
        .select("*")
        .eq("venue_id", venue_id)
        .eq("year", year)
        .maybe_single()
        .execute()
    )
    return res.data if res and res.data else None


def upsert_candidate(supabase, c: DeadlineCandidate) -> tuple[bool, bool]:
    """Returns (upserted, changed)."""
    existing = get_existing_event(supabase, c.venue_id, c.year)
    payload = {
        "venue_id": c.venue_id,
        "year": c.year,
        "submission_deadline": c.submission_deadline,
        "notification_date": c.notification_date,
        "conference_date": c.conference_date,
        "location": c.location,
    }

    changed = False
    if existing:
        for field in ("submission_deadline", "notification_date", "conference_date", "location"):
            if payload.get(field) != existing.get(field):
                changed = True
                break
        if not changed:
            return False, False
        supabase.table("venue_events").update(payload).eq("id", existing["id"]).execute()
    else:
        changed = True
        supabase.table("venue_events").insert(payload).execute()

    supabase.table("venue_deadline_sources").upsert({
        "venue_id": c.venue_id,
        "source": c.source,
        "raw_data": c.raw,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }, on_conflict="venue_id,source").execute()

    return True, changed


def run_all(
    supabase,
    *,
    wikicfp_limit: int = 100,
    direct_limit: int = 15,
    skip_wikicfp: bool = False,
    skip_direct: bool = False,
) -> RefreshStats:
    stats = RefreshStats()
    current_year = datetime.now(timezone.utc).year

    venues = load_conference_venues(supabase)
    stats.venues_scanned = len(venues)
    index = build_acronym_index(venues)

    candidates: list[DeadlineCandidate] = []

    try:
        ccf = fetch_ccf_deadlines(index, current_year)
        candidates.extend(ccf)
    except Exception as exc:
        stats.errors.append(f"ccf_deadlines: {exc}")

    covered = {c.venue_id for c in candidates}

    if not skip_wikicfp:
        try:
            wcfp = fetch_wikicfp(index, limit=wikicfp_limit)
            candidates.extend([c for c in wcfp if c.venue_id not in covered])
        except Exception as exc:
            stats.errors.append(f"wikicfp: {exc}")

    if not skip_direct:
        try:
            direct = fetch_direct_website(venues, covered, limit=direct_limit)
            candidates.extend(direct)
        except Exception as exc:
            stats.errors.append(f"direct_website: {exc}")

    merged = dedupe_candidates(candidates)
    stats.candidates_found = len(merged)

    for c in merged:
        try:
            upserted, changed = upsert_candidate(supabase, c)
            if upserted:
                stats.events_upserted += 1
                stats.sources_written += 1
            if changed:
                stats.events_changed += 1
        except Exception as exc:
            stats.errors.append(f"{c.acronym}/{c.year}: {exc}")

    return stats
