"""Fellowships router — list, detail, follow/unfollow."""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from supabase import Client

from auth import get_current_firebase_uid, get_optional_firebase_uid

router = APIRouter(prefix="/api/v1/fellowships", tags=["fellowships"])

_supabase: Client = None


def init_fellowships(supabase: Client):
    global _supabase
    _supabase = supabase


def _uid_to_user_id(firebase_uid: str) -> int:
    row = _supabase.table("users").select("user_id").eq("firebase_uid", firebase_uid).single().execute()
    if not row.data:
        raise HTTPException(status_code=404, detail="User not found")
    return row.data["user_id"]


def _mark_follows(items: list, user_id: Optional[int]) -> list:
    if not user_id or not items:
        return items
    ids = [f["id"] for f in items]
    follows = (
        _supabase.table("user_fellowship_follows")
        .select("fellowship_id")
        .eq("user_id", user_id)
        .in_("fellowship_id", ids)
        .execute()
    )
    followed_ids = {r["fellowship_id"] for r in (follows.data or [])}
    for f in items:
        f["is_following"] = f["id"] in followed_ids
    return items


@router.get("")
async def list_fellowships(
    q:            Optional[str]  = Query(None),
    category:     Optional[str]  = Query(None),
    country:      Optional[str]  = Query(None),
    rolling:      Optional[bool] = Query(None),
    hide_expired: bool           = Query(False),
    sort:         str            = Query("deadline_soonest"),
    limit:        int            = Query(100, le=500),
    offset:       int            = Query(0),
    firebase_uid: Optional[str]  = Depends(get_optional_firebase_uid),
):
    query = _supabase.table("fellowships").select("*")

    if q:
        query = query.or_(f"name.ilike.%{q}%,funder.ilike.%{q}%,description.ilike.%{q}%")
    if category:
        query = query.eq("category", category)
    if country:
        query = query.eq("country", country)
    if rolling is not None:
        query = query.eq("rolling_deadline", rolling)
    if hide_expired:
        from datetime import date
        query = query.or_(f"rolling_deadline.eq.true,deadline.gte.{date.today().isoformat()}")

    if sort == "name_az":
        query = query.order("name")
    else:
        query = query.order("rolling_deadline", desc=True).order("deadline", nulls_last=True)

    query = query.range(offset, offset + limit - 1)
    result = query.execute()
    items  = result.data or []

    user_id: Optional[int] = None
    if firebase_uid:
        try:
            user_id = _uid_to_user_id(firebase_uid)
        except Exception:
            pass

    return _mark_follows(items, user_id)


@router.get("/followed/{user_id_param}")
async def get_followed(
    user_id_param: int,
    firebase_uid: str = Depends(get_current_firebase_uid),
):
    db_user_id = _uid_to_user_id(firebase_uid)
    if db_user_id != user_id_param:
        raise HTTPException(status_code=403, detail="Forbidden")

    follows = (
        _supabase.table("user_fellowship_follows")
        .select("fellowship_id")
        .eq("user_id", db_user_id)
        .execute()
    )
    ids = [r["fellowship_id"] for r in (follows.data or [])]
    if not ids:
        return []

    result = _supabase.table("fellowships").select("*").in_("id", ids).execute()
    items  = result.data or []
    for f in items:
        f["is_following"] = True
    return items


@router.get("/{fellowship_id}")
async def get_fellowship(
    fellowship_id: str,
    firebase_uid: Optional[str] = Depends(get_optional_firebase_uid),
):
    row = _supabase.table("fellowships").select("*").eq("id", fellowship_id).maybe_single().execute()
    if not (row and row.data):
        raise HTTPException(status_code=404, detail="Fellowship not found")
    item = row.data

    if firebase_uid:
        try:
            user_id = _uid_to_user_id(firebase_uid)
            follow  = (
                _supabase.table("user_fellowship_follows")
                .select("fellowship_id")
                .eq("user_id", user_id)
                .eq("fellowship_id", fellowship_id)
                .maybe_single()
                .execute()
            )
            item["is_following"] = bool(follow.data)
        except Exception:
            item["is_following"] = False
    else:
        item["is_following"] = False
    return item


class FollowRequest(BaseModel):
    user_id: int


@router.post("/{fellowship_id}/follow")
async def toggle_follow(
    fellowship_id: str,
    body: FollowRequest,
    firebase_uid: str = Depends(get_current_firebase_uid),
):
    db_user_id = _uid_to_user_id(firebase_uid)
    if db_user_id != body.user_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    exists = (
        _supabase.table("user_fellowship_follows")
        .select("fellowship_id")
        .eq("user_id", db_user_id)
        .eq("fellowship_id", fellowship_id)
        .maybe_single()
        .execute()
    )
    if exists.data:
        _supabase.table("user_fellowship_follows").delete().eq("user_id", db_user_id).eq("fellowship_id", fellowship_id).execute()
        return {"action": "unfollowed", "fellowship_id": fellowship_id}
    else:
        _supabase.table("user_fellowship_follows").insert({"user_id": db_user_id, "fellowship_id": fellowship_id}).execute()
        return {"action": "followed", "fellowship_id": fellowship_id}
