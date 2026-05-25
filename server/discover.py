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


def _get_user_vector(firebase_uid: str) -> Optional[list]:
    user_row = _supabase.table("users").select("user_id").eq("firebase_uid", firebase_uid).single().execute()
    if not user_row.data:
        return None
    user_id  = user_row.data["user_id"]
    prof_row = _supabase.table("profile").select("problem_vector").eq("user_id", user_id).maybe_single().execute()
    if not (prof_row and prof_row.data) or not prof_row.data.get("problem_vector"):
        return None
    return prof_row.data["problem_vector"]


@router.get("/for-you")
async def for_you(
    limit: int = Query(20, le=60),
    firebase_uid: str = Depends(get_current_firebase_uid),
):
    vector = _get_user_vector(firebase_uid)
    if not vector:
        # Fall back to featured items if no profile vector yet
        fellowships = (
            _supabase.table("fellowships")
            .select("id,name,category,funder,deadline,rolling_deadline,website,featured")
            .eq("featured", True)
            .limit(8)
            .execute()
        )
        venues = (
            _supabase.table("venues")
            .select("id,type,acronym,full_name,field,core_rank,website")
            .limit(8)
            .execute()
        )
        items = []
        for f in (fellowships.data or []):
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
        for v in (venues.data or []):
            items.append({
                "item_type": f"venue_{v['type']}",
                "item_id":   v["id"],
                "title":     v["acronym"],
                "subtitle":  v.get("full_name", ""),
                "similarity": 0.0,
                "deadline":  None,
                "url":       v.get("website", ""),
                "meta":      {"tier": v.get("core_rank")},
            })
        return items

    # Call Supabase RPC for unified discovery
    try:
        result = _supabase.rpc("match_discovery", {
            "query_embedding": vector,
            "match_count":     limit,
        }).execute()
        return result.data or []
    except Exception:
        return []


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
