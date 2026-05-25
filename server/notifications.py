"""Notifications + deadline reminder cron endpoint."""

import os
from datetime import date, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, Header, HTTPException
from supabase import Client

from auth import get_current_firebase_uid

router = APIRouter(prefix="/api/v1", tags=["notifications"])

_supabase: Client = None


def init_notifications(supabase: Client):
    global _supabase
    _supabase = supabase


def _uid_to_user_id(firebase_uid: str) -> int:
    row = _supabase.table("users").select("user_id").eq("firebase_uid", firebase_uid).single().execute()
    if not row.data:
        raise HTTPException(status_code=404, detail="User not found")
    return row.data["user_id"]


@router.get("/notifications/{user_id_param}")
async def get_notifications(
    user_id_param: int,
    firebase_uid: str = Depends(get_current_firebase_uid),
):
    db_user_id = _uid_to_user_id(firebase_uid)
    if db_user_id != user_id_param:
        raise HTTPException(status_code=403, detail="Forbidden")

    result = (
        _supabase.table("notification")
        .select("*")
        .eq("user_id", db_user_id)
        .order("created_at", desc=True)
        .limit(50)
        .execute()
    )
    return result.data or []


@router.post("/notifications/mark-read")
async def mark_read(firebase_uid: str = Depends(get_current_firebase_uid)):
    db_user_id = _uid_to_user_id(firebase_uid)
    _supabase.table("notification").update({"is_read": True}).eq("user_id", db_user_id).execute()
    return {"ok": True}


@router.post("/cron/deadline-reminders")
async def deadline_reminders(x_cron_secret: Optional[str] = Header(None)):
    expected = os.getenv("CRON_SECRET", "")
    if not expected or x_cron_secret != expected:
        raise HTTPException(status_code=401, detail="Invalid cron secret")

    today   = date.today()
    sent    = 0

    # Find reminder_jobs due today
    jobs = (
        _supabase.table("reminder_jobs")
        .select("*")
        .lte("remind_at", today.isoformat())
        .eq("sent", False)
        .execute()
    )

    for job in (jobs.data or []):
        user_id   = job["user_id"]
        item_type = job["item_type"]
        item_id   = job["item_id"]

        # Fetch item name
        if item_type == "fellowship":
            item_row = _supabase.table("fellowships").select("name,deadline").eq("id", item_id).maybe_single().execute()
        else:
            item_row = _supabase.table("venues").select("acronym").eq("id", item_id).maybe_single().execute()

        if not (item_row and item_row.data):
            continue

        name = item_row.data.get("name") or item_row.data.get("acronym", "")
        dl   = item_row.data.get("deadline", "")

        # Days remaining
        try:
            days_left = (date.fromisoformat(str(dl)) - today).days
        except Exception:
            days_left = "?"

        message = f"Reminder: '{name}' deadline is in {days_left} day(s)."

        _supabase.table("notification").insert({
            "user_id": user_id,
            "message": message,
            "type":    "DeadlineReminder",
            "is_read": False,
        }).execute()

        _supabase.table("reminder_jobs").update({"sent": True}).eq("id", job["id"]).execute()
        sent += 1

    return {"sent": sent}
