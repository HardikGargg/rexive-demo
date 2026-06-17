"""
admin.py - auth-gated admin API for the venue ingestion trust pipeline.

Backs the Operations -> Ingestion UI surface. Read endpoints expose the health
summary, quarantine backlog, and anchor proposals; write endpoints apply or
reject them with the same trust rules as the CLI tools
(review_quarantine.py / approve_anchors.py), recording field-level provenance.

Access control: an authenticated Firebase user whose email is in ADMIN_EMAILS
(comma-separated env). If ADMIN_EMAILS is unset/empty the endpoints are open to
any authenticated user - acceptable for local dev, NOT for production.
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from supabase import Client

from auth import verify_firebase_token
from ingestion_health import compute_health

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])

_supabase: Client = None
_bearer = HTTPBearer(auto_error=False)


def init_admin(supabase: Client):
    global _supabase
    _supabase = supabase


def _admin_emails() -> set[str]:
    return {e.strip().lower() for e in os.getenv("ADMIN_EMAILS", "").split(",") if e.strip()}


async def require_admin(
    creds: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
) -> dict:
    if not creds or not creds.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    try:
        decoded = verify_firebase_token(creds.credentials)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=f"Invalid token: {e}")
    allow = _admin_emails()
    email = (decoded.get("email") or "").lower()
    if allow and email not in allow:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return decoded


# Field routing rules (mirror scripts/review_quarantine.py).
DEADLINE_FIELDS = {"submission_deadline", "notification_date", "conference_date", "location"}
CATALOG_INT_FIELDS = {"h_index"}
CATALOG_UNIQUE_FIELDS = {"issn", "openalex_id", "dblp_key"}
EMBEDDING_SENSITIVE_FIELDS = {"full_name", "website"}
ANCHOR_COLUMN = {"openalex": "openalex_id", "dblp": "dblp_key", "issn": "issn"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _venue_labels(venue_ids: list[str]) -> dict[str, dict]:
    ids = [v for v in {x for x in venue_ids if x}]
    if not ids:
        return {}
    rows = _supabase.table("venues").select("id, acronym, full_name").in_("id", ids).execute().data or []
    return {r["id"]: r for r in rows}


def _write_provenance(venue_id: str, event_year: Optional[int], field_name: str,
                      source: str, confidence: float, value: str) -> None:
    q = (
        _supabase.table("venue_field_provenance").select("id")
        .eq("venue_id", venue_id).eq("field_name", field_name)
    )
    q = q.eq("event_year", event_year) if event_year is not None else q.is_("event_year", "null")
    existing = q.execute()
    payload = {
        "venue_id": venue_id, "event_year": event_year, "field_name": field_name,
        "source": source, "confidence": confidence, "parsed_value": value,
        "observed_at": _now(), "applied_at": _now(),
    }
    if existing.data:
        _supabase.table("venue_field_provenance").update(payload).eq("id", existing.data[0]["id"]).execute()
    else:
        _supabase.table("venue_field_provenance").insert(payload).execute()


def _anchor_taken_by_other(column: str, value: str, venue_id: str) -> Optional[str]:
    rows = _supabase.table("venues").select("id").eq(column, value).execute().data or []
    for r in rows:
        if r["id"] != venue_id:
            return r["id"]
    return None


def _apply_quarantine_value(row: dict) -> tuple[bool, str]:
    venue_id = row.get("venue_id")
    field = row["field_name"]
    year = row.get("event_year")
    value = row.get("proposed_value")
    if not venue_id:
        return False, "no venue_id (unmatched); cannot apply"
    if value is None:
        return False, "proposed_value is NULL"

    if year is not None and field in DEADLINE_FIELDS:
        existing = (
            _supabase.table("venue_events").select("id")
            .eq("venue_id", venue_id).eq("year", year).maybe_single().execute()
        )
        if existing and existing.data:
            _supabase.table("venue_events").update({field: value}).eq("id", existing.data[0]["id"]).execute()
        else:
            _supabase.table("venue_events").insert({"venue_id": venue_id, "year": year, field: value}).execute()
        return True, f"venue_events.{field} (year {year})"

    if field in CATALOG_UNIQUE_FIELDS:
        clash = _anchor_taken_by_other(field, value, venue_id)
        if clash:
            return False, f"{field}={value} already held by venue {clash}"

    write_value: object = value
    if field in CATALOG_INT_FIELDS:
        try:
            write_value = int(float(value))
        except (TypeError, ValueError):
            return False, f"{field} expects an integer, got {value!r}"

    _supabase.table("venues").update({field: write_value}).eq("id", venue_id).execute()
    return True, f"venues.{field}"


# ── request bodies ────────────────────────────────────────────────────────────
class IdList(BaseModel):
    ids: list[int]
    note: Optional[str] = None


# ── health ────────────────────────────────────────────────────────────────────
@router.get("/ingestion/health")
async def ingestion_health(_: dict = Depends(require_admin)):
    return compute_health(_supabase)


# ── quarantine ────────────────────────────────────────────────────────────────
@router.get("/ingestion/quarantine")
async def list_quarantine(
    status_filter: str = "pending",
    limit: int = 200,
    _: dict = Depends(require_admin),
):
    rows = (
        _supabase.table("venue_data_quarantine").select("*")
        .eq("status", status_filter).order("created_at", desc=True).limit(limit).execute().data or []
    )
    labels = _venue_labels([r.get("venue_id") for r in rows])
    for r in rows:
        v = labels.get(r.get("venue_id")) or {}
        r["venue_acronym"] = v.get("acronym")
        r["venue_name"] = v.get("full_name")
    return rows


@router.post("/ingestion/quarantine/approve")
async def approve_quarantine(body: IdList, admin: dict = Depends(require_admin)):
    reviewer = admin.get("email") or admin.get("uid") or "admin"
    rows = (
        _supabase.table("venue_data_quarantine").select("*")
        .in_("id", body.ids).eq("status", "pending").execute().data or []
    )
    applied, skipped, embed_dirty = [], [], set()
    for r in rows:
        ok, msg = _apply_quarantine_value(r)
        if not ok:
            skipped.append({"id": r["id"], "reason": msg})
            continue
        _write_provenance(r["venue_id"], r.get("event_year"), r["field_name"],
                          f"{r['source']}+review", float(r["confidence"]), str(r["proposed_value"]))
        _supabase.table("venue_data_quarantine").update({
            "status": "approved", "reviewed_by": reviewer, "reviewed_at": _now(),
        }).eq("id", r["id"]).execute()
        if r["field_name"] in EMBEDDING_SENSITIVE_FIELDS and r.get("venue_id"):
            embed_dirty.add(r["venue_id"])
        applied.append({"id": r["id"], "applied_to": msg})
    return {"applied": applied, "skipped": skipped, "embedding_refresh_needed": sorted(embed_dirty)}


@router.post("/ingestion/quarantine/reject")
async def reject_quarantine(body: IdList, admin: dict = Depends(require_admin)):
    reviewer = admin.get("email") or admin.get("uid") or "admin"
    _supabase.table("venue_data_quarantine").update({
        "status": "rejected", "reviewed_by": reviewer, "reviewed_at": _now(),
    }).in_("id", body.ids).execute()
    return {"rejected": body.ids}


# ── anchor proposals ──────────────────────────────────────────────────────────
@router.get("/ingestion/anchor-proposals")
async def list_anchor_proposals(
    status_filter: str = "manual_review",
    limit: int = 200,
    _: dict = Depends(require_admin),
):
    rows = (
        _supabase.table("venue_anchor_proposals").select("*")
        .eq("proposal_status", status_filter)
        .order("match_confidence", desc=True).limit(limit).execute().data or []
    )
    labels = _venue_labels([r.get("venue_id") for r in rows])
    for r in rows:
        v = labels.get(r.get("venue_id")) or {}
        r["venue_acronym"] = v.get("acronym")
        r["venue_name"] = v.get("full_name")
    return rows


@router.post("/ingestion/anchor-proposals/approve")
async def approve_anchor_proposals(body: IdList, admin: dict = Depends(require_admin)):
    reviewer = admin.get("email") or admin.get("uid") or "admin"
    rows = _supabase.table("venue_anchor_proposals").select("*").in_("id", body.ids).execute().data or []
    applied, skipped = [], []
    for p in rows:
        if p["proposal_status"] == "unanchored" or not p.get("external_id") or p["external_id"] == "(none)":
            skipped.append({"id": p["id"], "reason": "not approvable (unanchored/no id)"})
            continue
        column = ANCHOR_COLUMN.get(p["external_id_type"])
        if not column:
            skipped.append({"id": p["id"], "reason": f"unknown type {p['external_id_type']}"})
            continue
        clash = _anchor_taken_by_other(column, p["external_id"], p["venue_id"])
        if clash:
            skipped.append({"id": p["id"], "reason": f"{column} already held by venue {clash}"})
            continue
        _supabase.table("venues").update({
            column: p["external_id"], "identity_status": "verified",
        }).eq("id", p["venue_id"]).execute()
        _write_provenance(p["venue_id"], None, column, f"anchor_pass:{p['external_id_type']}",
                          float(p["match_confidence"]), p["external_id"])
        _supabase.table("venue_anchor_proposals").update({
            "proposal_status": "proposed_verified", "reviewed_by": reviewer, "reviewed_at": _now(),
        }).eq("id", p["id"]).execute()
        applied.append({"id": p["id"], "verified": p["venue_id"]})
    return {"applied": applied, "skipped": skipped}


@router.post("/ingestion/anchor-proposals/reject")
async def reject_anchor_proposals(body: IdList, admin: dict = Depends(require_admin)):
    reviewer = admin.get("email") or admin.get("uid") or "admin"
    _supabase.table("venue_anchor_proposals").update({
        "proposal_status": "unanchored", "reviewed_by": reviewer, "reviewed_at": _now(),
        "evidence": {"rejected_note": body.note or ""},
    }).in_("id", body.ids).execute()
    return {"rejected": body.ids}
