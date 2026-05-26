"""
venues.py — Ported from ResNet with JWT auth added for follow/unfollow.
Fallback to direct table queries when v2 migrations are not yet applied.
"""

import re
from datetime import datetime, timezone, timedelta
from typing import Optional, List

from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel
from supabase import Client

from auth import get_current_firebase_uid, get_optional_firebase_uid

router = APIRouter(prefix="/api/v1/venues", tags=["venues"])

_supabase: Client = None


def init_venues(supabase: Client):
    global _supabase
    _supabase = supabase


# ─── Helpers ─────────────────────────────────────────────────────────────────

class FollowRequest(BaseModel):
    user_id: int


def _is_schema_missing(exc) -> bool:
    if isinstance(exc, dict):
        return exc.get("code", "") in ("PGRST202", "PGRST205")
    s = str(exc)
    return "PGRST202" in s or "PGRST205" in s or "schema cache" in s


def _annotate_with_next_event(venue: dict, events: list) -> dict:
    now    = datetime.now(timezone.utc)
    future = []
    for e in events:
        dl = e.get("submission_deadline")
        if dl:
            try:
                dt = datetime.fromisoformat(dl.replace("Z", "+00:00"))
                if dt > now:
                    future.append(e)
            except Exception:
                pass
    future.sort(key=lambda e: e["submission_deadline"])
    venue["next_event"] = future[0] if future else (events[-1] if events else None)
    if venue["next_event"]:
        venue["next_deadline"]   = venue["next_event"].get("submission_deadline")
        venue["next_event_year"] = venue["next_event"].get("year")
        venue["next_location"]   = venue["next_event"].get("location")
        venue["open_submission"] = bool(future)
    return venue


_OFFICIAL_SOURCES = ["dblp", "manual_official"]


def _has_new_papers(venue_id: str, seven_days_ago: str) -> bool:
    try:
        pv = (
            _supabase.table("paper_venue")
            .select("paper_id")
            .eq("venue_id", venue_id)
            .in_("ingestion_source", _OFFICIAL_SOURCES)
            .execute()
        )
        ids = [row["paper_id"] for row in (pv.data or [])]
        if not ids:
            return False
        recent = (
            _supabase.table("paper")
            .select("paper_id")
            .gte("created_at", seven_days_ago)
            .in_("paper_id", ids)
            .execute()
        )
        return bool(recent.data)
    except Exception:
        return False


def _has_deadline_update(venue_id: str, since_iso: str) -> bool:
    try:
        recent = (
            _supabase.table("venue_updates_log")
            .select("id")
            .eq("venue_id", venue_id)
            .gte("logged_at", since_iso)
            .in_("field", ["submission_deadline", "notification_date", "conference_date"])
            .limit(1)
            .execute()
        )
        return bool(recent.data)
    except Exception:
        return False


def _fallback_get_all_venues(type_filter: Optional[str] = None) -> list:
    q = _supabase.table("venues").select("*").order("acronym")
    if type_filter:
        q = q.eq("type", type_filter)
    res    = q.execute()
    venues = res.data or []
    for v in venues:
        try:
            ev = (
                _supabase.table("venue_events")
                .select("*")
                .eq("venue_id", v["id"])
                .order("year", desc=True)
                .limit(3)
                .execute()
            )
            _annotate_with_next_event(v, ev.data or [])
        except Exception:
            v["next_event"] = None
    return venues


def _fallback_get_venue_papers(venue_id: str, limit: int = 20) -> dict:
    try:
        res = (
            _supabase.table("paper_venue")
            .select("paper_id, paper(*)")
            .eq("venue_id", venue_id)
            .in_("ingestion_source", _OFFICIAL_SOURCES)
            .order("paper_id", desc=True)
            .limit(limit)
            .execute()
        )
        items = [row["paper"] for row in (res.data or []) if row.get("paper")]
        return {"items": items, "total": len(items), "page": 1, "page_size": limit, "has_more": False}
    except Exception:
        return {"items": [], "total": 0, "page": 1, "page_size": limit, "has_more": False}


def _uid_to_user_id(firebase_uid: str) -> int:
    row = _supabase.table("users").select("user_id").eq("firebase_uid", firebase_uid).single().execute()
    if not row.data:
        raise HTTPException(status_code=404, detail="User not found")
    return row.data["user_id"]


# ─── Routes ──────────────────────────────────────────────────────────────────

@router.get("")
async def get_all_venues(
    type:            Optional[str]       = Query(None),
    core_tier:       Optional[List[str]] = Query(None),
    area_slug:       Optional[List[str]] = Query(None),
    q:               Optional[str]       = Query(None),
    open_submission: Optional[bool]      = Query(None),
    sort:            str                 = Query("acronym"),
    limit:           int                 = Query(100, ge=1, le=200),
    offset:          int                 = Query(0, ge=0),
):
    try:
        res = _supabase.rpc("list_venues_filtered", {
            "p_type":            type,
            "p_core_tiers":      core_tier or None,
            "p_area_slugs":      area_slug or None,
            "p_q":               q or None,
            "p_open_submission": open_submission,
            "p_sort":            sort,
            "p_limit":           limit,
            "p_offset":          offset,
        }).execute()
        if isinstance(res.data, dict) and _is_schema_missing(res.data):
            raise RuntimeError("rpc_missing")
        return res.data or []
    except Exception as e:
        if _is_schema_missing(e) or "rpc_missing" in str(e):
            return _fallback_get_all_venues(type_filter=type)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/areas")
async def get_research_areas():
    try:
        res = _supabase.table("research_area").select("id, slug, label, sort_order").order("sort_order").execute()
        if isinstance(res.data, dict) and _is_schema_missing(res.data):
            return []
        return res.data or []
    except Exception as e:
        if _is_schema_missing(e):
            return []
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/followed/{user_id}")
async def get_followed_venues(
    user_id: int,
    firebase_uid: Optional[str] = Depends(get_optional_firebase_uid),
):
    seven_days_ago = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
    thirty_days_ago = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
    try:
        follows = (
            _supabase.table("user_follows")
            .select("venue_id, venues(*)")
            .eq("user_id", user_id)
            .execute()
        )
        venues = []
        for row in (follows.data or []):
            v = row.get("venues")
            if not v:
                continue
            ev = (
                _supabase.table("venue_events")
                .select("*")
                .eq("venue_id", v["id"])
                .order("year", desc=True)
                .limit(3)
                .execute()
            )
            _annotate_with_next_event(v, ev.data or [])
            v["has_new_papers"] = _has_new_papers(v["id"], seven_days_ago)
            v["has_deadline_update"] = _has_deadline_update(v["id"], thirty_days_ago)
            v["is_following"]   = True
            venues.append(v)
        return venues
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{venue_id}/updates")
async def get_venue_updates(
    venue_id: str,
    since: Optional[str] = Query(None, description="ISO timestamp; defaults to 30 days ago"),
    limit: int = Query(20, ge=1, le=100),
):
    try:
        since_iso = since
        if not since_iso:
            since_iso = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()

        res = (
            _supabase.table("venue_updates_log")
            .select("id, field, old_value, new_value, source, year, logged_at")
            .eq("venue_id", venue_id)
            .gte("logged_at", since_iso)
            .order("logged_at", desc=True)
            .limit(limit)
            .execute()
        )
        return res.data or []
    except Exception as e:
        if _is_schema_missing(e):
            return []
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{venue_id}")
async def get_venue(venue_id: str, user_id: Optional[int] = Query(None)):
    try:
        v_res = _supabase.table("venues").select("*").eq("id", venue_id).single().execute()
        if not v_res.data:
            raise HTTPException(status_code=404, detail="Venue not found")
        venue = v_res.data

        ev_res = (
            _supabase.table("venue_events")
            .select("*")
            .eq("venue_id", venue_id)
            .order("year", desc=True)
            .execute()
        )
        venue["events"] = ev_res.data or []
        _annotate_with_next_event(venue, venue["events"])

        try:
            ra_res = (
                _supabase.table("venue_research_area")
                .select("research_area(slug, label, sort_order)")
                .eq("venue_id", venue_id)
                .execute()
            )
            if isinstance(ra_res.data, dict) and _is_schema_missing(ra_res.data):
                venue["research_areas"] = []
            else:
                venue["research_areas"] = [row["research_area"] for row in (ra_res.data or []) if row.get("research_area")]
        except Exception:
            venue["research_areas"] = []

        try:
            papers_res = _supabase.rpc("list_venue_papers", {
                "p_venue_id": venue_id, "p_sort": "pub_date_desc", "p_page": 1, "p_page_size": 20,
            }).execute()
            if isinstance(papers_res.data, dict) and _is_schema_missing(papers_res.data):
                raise RuntimeError("rpc_missing")
            papers_payload    = papers_res.data or {}
            venue["papers"]       = papers_payload.get("items", [])
            venue["papers_total"] = papers_payload.get("total", 0)
        except Exception as e2:
            if _is_schema_missing(e2) or "rpc_missing" in str(e2):
                fb = _fallback_get_venue_papers(venue_id)
                venue["papers"] = fb["items"]; venue["papers_total"] = fb["total"]
            else:
                venue["papers"] = []; venue["papers_total"] = 0

        if user_id:
            follow_res = (
                _supabase.table("user_follows")
                .select("id")
                .eq("user_id", user_id)
                .eq("venue_id", venue_id)
                .execute()
            )
            venue["is_following"] = bool(follow_res.data)
        else:
            venue["is_following"] = False

        thirty_days_ago = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
        venue["has_deadline_update"] = _has_deadline_update(venue_id, thirty_days_ago)
        try:
            upd = (
                _supabase.table("venue_updates_log")
                .select("id, field, old_value, new_value, source, year, logged_at")
                .eq("venue_id", venue_id)
                .gte("logged_at", thirty_days_ago)
                .order("logged_at", desc=True)
                .limit(5)
                .execute()
            )
            venue["recent_updates"] = upd.data or []
        except Exception:
            venue["recent_updates"] = []

        return venue
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{venue_id}/papers")
async def get_venue_papers(
    venue_id:         str,
    year_from:        Optional[int]  = Query(None),
    year_to:          Optional[int]  = Query(None),
    proceedings_year: Optional[int]  = Query(None),
    sort:             str            = Query("pub_date_desc"),
    page:             int            = Query(1, ge=1),
    page_size:        int            = Query(20, ge=1, le=100),
):
    try:
        res = _supabase.rpc("list_venue_papers", {
            "p_venue_id":         venue_id,
            "p_year_from":        year_from,
            "p_year_to":          year_to,
            "p_proceedings_year": proceedings_year,
            "p_sort":             sort,
            "p_page":             page,
            "p_page_size":        page_size,
        }).execute()
        if isinstance(res.data, dict) and _is_schema_missing(res.data):
            raise RuntimeError("rpc_missing")
        return res.data or {"items": [], "total": 0, "page": page, "page_size": page_size, "has_more": False}
    except Exception as e:
        if _is_schema_missing(e) or "rpc_missing" in str(e):
            return _fallback_get_venue_papers(venue_id, limit=page_size)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{venue_id}/papers/years")
async def get_venue_paper_years(venue_id: str):
    try:
        res = (
            _supabase.table("paper_venue")
            .select("proceedings_year")
            .eq("venue_id", venue_id)
            .not_.is_("proceedings_year", "null")
            .execute()
        )
        years = sorted({row["proceedings_year"] for row in (res.data or []) if row.get("proceedings_year")}, reverse=True)
        return years
    except Exception as e:
        if _is_schema_missing(e):
            return []
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{venue_id}/related-papers")
async def get_related_papers(venue_id: str, limit: int = Query(15, ge=1, le=50)):
    try:
        v_res = _supabase.table("venues").select("field").eq("id", venue_id).single().execute()
        field = v_res.data.get("field") if v_res.data else None
        if not field:
            return []
        res = (
            _supabase.table("paper")
            .select("*")
            .ilike("category", f"%{field}%")
            .limit(limit)
            .execute()
        )
        return res.data or []
    except Exception:
        return []


@router.post("/{venue_id}/follow")
async def toggle_follow(
    venue_id:     str,
    body:         FollowRequest,
    firebase_uid: str = Depends(get_current_firebase_uid),
):
    db_user_id = _uid_to_user_id(firebase_uid)
    if db_user_id != body.user_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    exists = (
        _supabase.table("user_follows")
        .select("id")
        .eq("user_id", db_user_id)
        .eq("venue_id", venue_id)
        .execute()
    )
    if exists.data:
        _supabase.table("user_follows").delete().eq("user_id", db_user_id).eq("venue_id", venue_id).execute()
        return {"action": "unfollowed", "venue_id": venue_id}
    else:
        _supabase.table("user_follows").insert({"user_id": db_user_id, "venue_id": venue_id}).execute()
        return {"action": "followed", "venue_id": venue_id}
