"""Rexive API — slim FastAPI with Firebase JWT auth."""

import logging
import os
from typing import Optional

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from supabase import create_client, Client

load_dotenv()

logger = logging.getLogger("rexive")

from auth import get_current_firebase_uid, verify_firebase_token
from venues import router as venues_router, init_venues
from fellowships import router as fellowships_router, init_fellowships
from discover import router as discover_router, init_discover
from profile import router as profile_router, init_profile
from notifications import router as notifications_router, init_notifications
from taxonomy import router as taxonomy_router, init_taxonomy
from admin import router as admin_router, init_admin

app = FastAPI(title="Rexive API", version="1.0.0")

# ─── CORS ─────────────────────────────────────────────────────────────────────
# Production web origins are always allowed so a missing/wrong Railway env var
# cannot block the live site. CORS_ORIGINS adds extras (e.g. preview URLs).
_PRODUCTION_WEB_ORIGINS = (
    "https://www.rexive.info",
    "https://rexive.info",
    "https://www.rexive.app",
    "https://rexive.app",
)


def _parse_cors_origins() -> list[str]:
    raw = os.getenv("CORS_ORIGINS", "http://localhost:5173")
    from_env = [
        o.strip().strip('"').strip("'")
        for o in raw.split(",")
        if o.strip()
    ]
    return list(dict.fromkeys(from_env + list(_PRODUCTION_WEB_ORIGINS)))


origins = _parse_cors_origins()
origin_regex = os.getenv(
    "CORS_ORIGIN_REGEX",
    r"https://([\w-]+\.)?rexive\.(info|app)",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=origin_regex,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
logger.info("CORS allow_origins=%s allow_origin_regex=%s", origins, origin_regex)

# ─── Supabase client ──────────────────────────────────────────────────────────
supabase: Client = create_client(
    os.environ["SUPABASE_URL"],
    os.environ["SUPABASE_SERVICE_KEY"],
)

# ─── Init routers ─────────────────────────────────────────────────────────────
init_venues(supabase)
init_fellowships(supabase)
init_discover(supabase)
init_profile(supabase)
init_notifications(supabase)
init_taxonomy(supabase)
init_admin(supabase)

app.include_router(venues_router)
app.include_router(fellowships_router)
app.include_router(discover_router)
app.include_router(profile_router)
app.include_router(notifications_router)
app.include_router(taxonomy_router)
app.include_router(admin_router)


# ─── Auth sync ────────────────────────────────────────────────────────────────

class SyncBody(BaseModel):
    displayName: Optional[str] = None
    email:       Optional[str] = None
    photoUrl:    Optional[str] = None


@app.post("/api/v1/auth/sync")
async def auth_sync(
    body:         SyncBody,
    firebase_uid: str = Depends(get_current_firebase_uid),
):
    """Upsert Firebase user into Supabase users table. Returns user + needs_onboarding."""
    name = body.displayName or (body.email or "").split("@")[0]

    # Upsert user
    result = supabase.table("users").upsert(
        {
            "firebase_uid": firebase_uid,
            "email":        body.email,
            "name":         name,
            "avatar_url":   body.photoUrl,
        },
        on_conflict="firebase_uid",
    ).execute()

    user_row = result.data[0] if result.data else None
    if not user_row:
        # Fallback: fetch existing
        existing = supabase.table("users").select("*").eq("firebase_uid", firebase_uid).single().execute()
        user_row = existing.data

    if not user_row:
        raise HTTPException(status_code=500, detail="Could not create or fetch user")

    user_id = user_row["user_id"]

    # Check if profile exists
    prof = supabase.table("profile").select("user_id").eq("user_id", user_id).maybe_single().execute()
    needs_onboarding = not bool(prof and prof.data)

    return {
        "user": {
            "user_id":         user_id,
            "firebase_uid":    firebase_uid,
            "email":           user_row.get("email"),
            "name":            user_row.get("name"),
            "avatar_url":      user_row.get("avatar_url"),
            "role":            user_row.get("role", "Researcher"),
            "needs_onboarding": needs_onboarding,
        },
        "needs_onboarding": needs_onboarding,
    }


@app.get("/health")
async def health():
    return {"status": "ok", "service": "rexive-api"}


if __name__ == "__main__":
    import uvicorn
    reload = os.getenv("DEV_RELOAD", "false").lower() == "true"
    port = int(os.getenv("PORT", "8000"))
    try:
        uvicorn.run("main:app", host="0.0.0.0", port=port, reload=reload)
    except KeyboardInterrupt:
        pass
