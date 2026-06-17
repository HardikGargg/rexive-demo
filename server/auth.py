"""Firebase Admin JWT middleware for Rexive."""

import json
import os
from functools import lru_cache
from typing import Optional

import firebase_admin
from firebase_admin import auth as firebase_auth, credentials
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

bearer_scheme = HTTPBearer(auto_error=False)


def _load_credentials():
    """Local dev: firebase-admin.json file. Railway/production: FIREBASE_SERVICE_ACCOUNT_JSON env."""
    json_env = os.getenv("FIREBASE_SERVICE_ACCOUNT_JSON")
    if json_env:
        return credentials.Certificate(json.loads(json_env))

    cred_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "firebase-admin.json")
    if os.path.exists(cred_path):
        return credentials.Certificate(cred_path)

    return credentials.ApplicationDefault()


@lru_cache(maxsize=1)
def _get_app():
    project = os.getenv("FIREBASE_PROJECT_ID")
    cred = _load_credentials()
    if not firebase_admin._apps:
        firebase_admin.initialize_app(cred, {"projectId": project})
    return firebase_admin.get_app()


def verify_firebase_token(token: str) -> dict:
    _get_app()
    return firebase_auth.verify_id_token(token)


async def get_current_firebase_uid(
    creds: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> str:
    """Dependency: extracts and verifies Firebase JWT; returns firebase_uid."""
    if not creds or not creds.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    try:
        decoded = verify_firebase_token(creds.credentials)
        return decoded["uid"]
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=f"Invalid token: {e}")


async def get_optional_firebase_uid(
    creds: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> Optional[str]:
    """Dependency: returns firebase_uid or None for unauthenticated access."""
    if not creds or not creds.credentials:
        return None
    try:
        decoded = verify_firebase_token(creds.credentials)
        return decoded["uid"]
    except Exception:
        return None
