"""Profile CRUD + embedding generation."""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from supabase import Client

from auth import get_current_firebase_uid
from embeddings import embed, profile_text

router = APIRouter(prefix="/api/v1/profile", tags=["profile"])

_supabase: Client = None


def init_profile(supabase: Client):
    global _supabase
    _supabase = supabase


class ProfileIn(BaseModel):
    role: Optional[str] = None
    academic_background: str
    current_research_problem: str = ""
    research_interests: str = ""
    bio: str = ""


def _resolve_user_id(firebase_uid: str) -> int:
    row = _supabase.table("users").select("user_id").eq("firebase_uid", firebase_uid).single().execute()
    if not row.data:
        raise HTTPException(status_code=404, detail="User not found")
    return row.data["user_id"]


def _compute_and_store_vector(user_id: int, payload: ProfileIn):
    text   = profile_text(payload.academic_background, payload.current_research_problem, payload.research_interests)
    vector = embed(text)
    _supabase.table("profile").upsert({
        "user_id":                  user_id,
        "academic_background":      payload.academic_background,
        "current_research_problem": payload.current_research_problem,
        "research_interests":       payload.research_interests,
        "bio":                      payload.bio,
        "problem_vector":           vector,
    }, on_conflict="user_id").execute()


@router.get("")
async def get_profile(firebase_uid: str = Depends(get_current_firebase_uid)):
    user_id = _resolve_user_id(firebase_uid)
    row = _supabase.table("profile").select("*").eq("user_id", user_id).maybe_single().execute()
    if not (row and row.data):
        return None
    data = row.data
    data["has_vector"] = bool(data.get("problem_vector"))
    data.pop("problem_vector", None)  # Don't expose raw vector to client
    return data


@router.post("", status_code=201)
async def create_profile(
    payload: ProfileIn,
    firebase_uid: str = Depends(get_current_firebase_uid),
):
    user_id = _resolve_user_id(firebase_uid)
    if payload.role:
        _supabase.table("users").update({"role": payload.role}).eq("user_id", user_id).execute()
    _compute_and_store_vector(user_id, payload)
    return {"ok": True}


@router.put("")
async def update_profile(
    payload: ProfileIn,
    firebase_uid: str = Depends(get_current_firebase_uid),
):
    user_id = _resolve_user_id(firebase_uid)
    _compute_and_store_vector(user_id, payload)
    return {"ok": True}
