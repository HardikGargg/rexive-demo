"""Taxonomy router — list domains & labels, manage user interests."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from supabase import Client

from auth import get_current_firebase_uid

router = APIRouter(prefix="/api/v1/taxonomy", tags=["taxonomy"])

_supabase: Client = None


def init_taxonomy(supabase: Client):
    global _supabase
    _supabase = supabase


# ─── Helpers ─────────────────────────────────────────────────────────────────

def _resolve_user_id(firebase_uid: str) -> int:
    row = _supabase.table("users").select("user_id").eq("firebase_uid", firebase_uid).single().execute()
    if not row.data:
        raise HTTPException(status_code=404, detail="User not found")
    return row.data["user_id"]


# ─── Models ──────────────────────────────────────────────────────────────────

class InterestsBody(BaseModel):
    label_slugs: List[str]  # e.g. ["cs.ai", "cs.cv", "math.algebra"]


# ─── Routes: taxonomy listing ────────────────────────────────────────────────

@router.get("/domains")
async def get_domains():
    """Return all taxonomy domains ordered by sort_order."""
    try:
        res = _supabase.table("taxonomy_domain").select("*").order("sort_order").execute()
        return res.data or []
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/labels")
async def get_labels(domain_slug: Optional[str] = Query(None)):
    """Return all taxonomy labels, optionally filtered by domain slug."""
    try:
        if domain_slug:
            # Look up domain id first
            dom = (
                _supabase.table("taxonomy_domain")
                .select("id")
                .eq("slug", domain_slug)
                .maybe_single()
                .execute()
            )
            if not (dom and dom.data):
                return []
            domain_id = dom.data["id"]
            res = (
                _supabase.table("taxonomy_label")
                .select("id, domain_id, slug, short_code, label, sort_order")
                .eq("domain_id", domain_id)
                .order("sort_order")
                .execute()
            )
        else:
            res = (
                _supabase.table("taxonomy_label")
                .select("id, domain_id, slug, short_code, label, sort_order")
                .order("domain_id")
                .order("sort_order")
                .execute()
            )
        return res.data or []
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/tree")
async def get_taxonomy_tree():
    """Return full taxonomy as a nested structure: domains → labels."""
    try:
        domains = _supabase.table("taxonomy_domain").select("*").order("sort_order").execute()
        labels = (
            _supabase.table("taxonomy_label")
            .select("id, domain_id, slug, short_code, label, sort_order")
            .order("sort_order")
            .execute()
        )

        domain_list = domains.data or []
        label_list = labels.data or []

        # Group labels by domain_id
        label_map: dict[int, list] = {}
        for lbl in label_list:
            did = lbl["domain_id"]
            label_map.setdefault(did, []).append(lbl)

        tree = []
        for d in domain_list:
            tree.append({
                **d,
                "labels": label_map.get(d["id"], []),
            })
        return tree
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ─── Routes: user interests ─────────────────────────────────────────────────

@router.get("/interests")
async def get_user_interests(firebase_uid: str = Depends(get_current_firebase_uid)):
    """Return the authenticated user's selected taxonomy label slugs."""
    user_id = _resolve_user_id(firebase_uid)
    try:
        res = (
            _supabase.table("user_interests")
            .select("label_id, taxonomy_label(slug, short_code, label, domain_id)")
            .eq("user_id", user_id)
            .execute()
        )
        items = []
        for row in (res.data or []):
            lbl = row.get("taxonomy_label")
            if lbl:
                items.append(lbl)
        return items
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/interests")
async def update_user_interests(
    body: InterestsBody,
    firebase_uid: str = Depends(get_current_firebase_uid),
):
    """Replace user interests with the provided label slugs (full replace)."""
    user_id = _resolve_user_id(firebase_uid)

    # Resolve slugs to label IDs
    if body.label_slugs:
        labels_res = (
            _supabase.table("taxonomy_label")
            .select("id, slug")
            .in_("slug", body.label_slugs)
            .execute()
        )
        found = {row["slug"]: row["id"] for row in (labels_res.data or [])}
    else:
        found = {}

    # Delete existing interests
    _supabase.table("user_interests").delete().eq("user_id", user_id).execute()

    # Insert new interests
    if found:
        rows = [{"user_id": user_id, "label_id": lid} for lid in found.values()]
        _supabase.table("user_interests").insert(rows).execute()

    return {
        "ok": True,
        "count": len(found),
        "resolved": list(found.keys()),
    }
