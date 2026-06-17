"""Discover router — personalised vector homepage feed."""

from typing import Optional
from fastapi import APIRouter, Depends, Query
from supabase import Client

from auth import get_current_firebase_uid

router = APIRouter(prefix="/api/v1/discover", tags=["discover"])

_supabase: Client = None


def init_discover(supabase: Client):
    global _supabase
    _supabase = supabase


def _get_user_id(firebase_uid: str) -> int | None:
    user_row = _supabase.table("users").select("user_id").eq("firebase_uid", firebase_uid).single().execute()
    if not user_row.data:
        return None
    return user_row.data["user_id"]


def _get_user_vector(firebase_uid: str) -> Optional[list]:
    user_row = _supabase.table("users").select("user_id").eq("firebase_uid", firebase_uid).single().execute()
    if not user_row.data:
        return None
    user_id  = user_row.data["user_id"]
    prof_row = _supabase.table("profile").select("problem_vector").eq("user_id", user_id).maybe_single().execute()
    if not (prof_row and prof_row.data) or not prof_row.data.get("problem_vector"):
        return None
    return prof_row.data["problem_vector"]


def _user_has_labels(user_id: int) -> bool:
    """Check if user has any taxonomy interest labels selected."""
    try:
        res = _supabase.table("user_interests").select("label_id").eq("user_id", user_id).limit(1).execute()
        return bool(res.data)
    except Exception:
        return False


@router.get("/for-you")
async def for_you(
    limit: int = Query(40, le=80),
    min_similarity: float = Query(0.15, ge=0.0, le=1.0),
    firebase_uid: str = Depends(get_current_firebase_uid),
):
    vector = _get_user_vector(firebase_uid)
    user_id = _get_user_id(firebase_uid)
    has_labels = user_id is not None and _user_has_labels(user_id)

    if not vector and not has_labels:
        # Fall back to top-tier A* venues + featured fellowships
        return _fallback_top_items()

    # Prefer hybrid ranking when user has taxonomy labels
    if has_labels:
        try:
            result = _supabase.rpc("match_discovery_hybrid", {
                "p_user_id":        user_id,
                "query_embedding":  vector,   # may be None
                "match_count":      limit,
                "match_threshold":  min_similarity if vector else 0.0,
                "label_boost":      0.30,
            }).execute()
            return result.data or []
        except Exception:
            pass  # Fall through to vector-only if hybrid RPC not available

    # Vector-only fallback (original behaviour)
    if vector:
        try:
            result = _supabase.rpc("match_discovery", {
                "query_embedding": vector,
                "match_count":     limit,
                "match_threshold": min_similarity,
            }).execute()
            return result.data or []
        except Exception:
            return []

    # Final fallback — return top-tier items even without a vector
    return _fallback_top_items()


def _enrich_venue_deadlines(venue_ids: list[str]) -> dict[str, str | None]:
    """Look up the next upcoming deadline for a list of venue IDs."""
    deadlines: dict[str, str | None] = {}
    if not venue_ids:
        return deadlines
    try:
        from datetime import date
        today = date.today().isoformat()
        events_res = (
            _supabase.table("venue_events")
            .select("venue_id,submission_deadline")
            .in_("venue_id", venue_ids)
            .gte("submission_deadline", today)
            .order("submission_deadline")
            .execute()
        )
        seen: set[str] = set()
        for ev in (events_res.data or []):
            vid = str(ev["venue_id"])
            if vid not in seen:
                deadlines[vid] = ev.get("submission_deadline")
                seen.add(vid)
    except Exception:
        pass
    return deadlines


def _fallback_top_items() -> list[dict]:
    """Return top-tier A*/A venues + featured fellowships when no personalisation is available."""
    # Top-tier CS/ECE venues (A* first, then A)
    venues = (
        _supabase.table("venues")
        .select("id,type,acronym,full_name,field,core_rank,website,domain")
        .in_("core_rank", ["A*", "A"])
        .in_("domain", ["cs", "ece"])
        .limit(16)
        .execute()
    )
    venue_rows = venues.data or []
    # Sort A* before A
    venue_rows.sort(key=lambda v: (0 if v.get("core_rank") == "A*" else 1))

    venue_ids = [str(v["id"]) for v in venue_rows]
    deadlines = _enrich_venue_deadlines(venue_ids)

    # Featured fellowships
    fellowships = (
        _supabase.table("fellowships")
        .select("id,name,category,funder,deadline,rolling_deadline,website,featured,domain")
        .eq("featured", True)
        .limit(10)
        .execute()
    )

    items: list[dict] = []
    for v in venue_rows:
        vid = str(v["id"])
        items.append({
            "item_type": f"venue_{v['type']}",
            "item_id":   vid,
            "title":     v["acronym"],
            "subtitle":  v.get("full_name", ""),
            "similarity": 0.0,
            "label_score": 0.0,
            "deadline":  deadlines.get(vid),
            "url":       v.get("website", ""),
            "meta":      {"tier": v.get("core_rank"), "field": v.get("field"), "domain": v.get("domain")},
        })
    for f in (fellowships.data or []):
        items.append({
            "item_type": "fellowship",
            "item_id":   f["id"],
            "title":     f["name"],
            "subtitle":  f.get("funder", ""),
            "similarity": 0.0,
            "label_score": 0.0,
            "deadline":  f.get("deadline"),
            "url":       f.get("website", ""),
            "meta":      {"category": f.get("category"), "domain": f.get("domain")},
        })
    return items


@router.get("/venues")
async def recommended_venues(
    limit: int = Query(12, le=30),
    min_similarity: float = Query(0.15, ge=0.0, le=1.0),
    firebase_uid: str = Depends(get_current_firebase_uid),
):
    """Return venues ranked by similarity to the user's research profile."""
    vector = _get_user_vector(firebase_uid)
    if not vector:
        # Return top CS/ECE A* venues as fallback
        venues = (
            _supabase.table("venues")
            .select("id,type,acronym,full_name,field,core_rank,website")
            .in_("core_rank", ["A*", "A"])
            .in_("domain", ["cs", "ece"])
            .limit(limit)
            .execute()
        )
        venue_rows = venues.data or []
        venue_rows.sort(key=lambda v: (0 if v.get("core_rank") == "A*" else 1))
        venue_ids = [str(v["id"]) for v in venue_rows]
        deadlines = _enrich_venue_deadlines(venue_ids)
        return [{
            "item_type": f"venue_{v.get('type', 'conference')}",
            "item_id":   str(v["id"]),
            "title":     v.get("acronym", ""),
            "subtitle":  v.get("full_name", ""),
            "similarity": 0.0,
            "deadline":  deadlines.get(str(v["id"])),
            "url":       v.get("website", ""),
            "meta":      {"tier": v.get("core_rank"), "field": v.get("field")},
        } for v in venue_rows]

    try:
        result = _supabase.rpc("match_venues", {
            "query_embedding":  vector,
            "match_count":      limit,
            "match_threshold":  min_similarity,
        }).execute()
        rows = result.data or []
    except Exception:
        return []

    venue_ids = [str(r["id"]) for r in rows]
    deadlines = _enrich_venue_deadlines(venue_ids)

    items = []
    for r in rows:
        vid = str(r["id"])
        vtype = r.get("type", "conference")
        items.append({
            "item_type": f"venue_{vtype}",
            "item_id":   vid,
            "title":     r.get("acronym", ""),
            "subtitle":  r.get("full_name", ""),
            "similarity": r.get("similarity", 0.0),
            "deadline":  deadlines.get(vid),
            "url":       r.get("website", ""),
            "meta":      {"tier": r.get("core_rank"), "field": r.get("field")},
        })
    return items


@router.get("/fellowships")
async def recommended_fellowships(
    limit: int = Query(12, le=30),
    min_similarity: float = Query(0.15, ge=0.0, le=1.0),
    firebase_uid: str = Depends(get_current_firebase_uid),
):
    """Return fellowships ranked by similarity to the user's research profile."""
    vector = _get_user_vector(firebase_uid)
    if not vector:
        # Return featured fellowships as fallback
        fellowships = (
            _supabase.table("fellowships")
            .select("id,name,category,funder,deadline,rolling_deadline,website,featured,domain")
            .eq("featured", True)
            .limit(limit)
            .execute()
        )
        return [{
            "item_type": "fellowship",
            "item_id":   f["id"],
            "title":     f["name"],
            "subtitle":  f.get("funder", ""),
            "similarity": 0.0,
            "deadline":  f.get("deadline"),
            "url":       f.get("website", ""),
            "meta":      {"category": f.get("category"), "domain": f.get("domain")},
        } for f in (fellowships.data or [])]

    try:
        result = _supabase.rpc("match_fellowships", {
            "query_embedding":  vector,
            "match_count":      limit,
            "match_threshold":  min_similarity,
        }).execute()
        rows = result.data or []
    except Exception:
        return []

    items = []
    for r in rows:
        items.append({
            "item_type": "fellowship",
            "item_id":   r.get("id", ""),
            "title":     r.get("name", ""),
            "subtitle":  r.get("funder", ""),
            "similarity": r.get("similarity", 0.0),
            "deadline":  r.get("deadline"),
            "url":       r.get("website", ""),
            "meta":      {"category": r.get("category"), "country": r.get("country")},
        })
    return items


@router.get("/closing-soon")
async def closing_soon(
    days: int = Query(30, le=90),
    firebase_uid: str = Depends(get_current_firebase_uid),
):
    from datetime import date, timedelta
    today = date.today()
    cutoff = (today + timedelta(days=days)).isoformat()

    result = (
        _supabase.table("fellowships")
        .select("id,name,category,funder,deadline,website")
        .gte("deadline", today.isoformat())
        .lte("deadline", cutoff)
        .eq("rolling_deadline", False)
        .order("deadline")
        .limit(20)
        .execute()
    )
    items = []
    for f in (result.data or []):
        items.append({
            "item_type": "fellowship",
            "item_id":   f["id"],
            "title":     f["name"],
            "subtitle":  f.get("funder", ""),
            "similarity": 0.0,
            "deadline":  f.get("deadline"),
            "url":       f.get("website", ""),
            "meta":      {"category": f.get("category")},
        })
    return items
