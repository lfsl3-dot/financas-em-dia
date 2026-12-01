"""Supabase client configuration."""

import base64
import json
import os

from supabase import Client, create_client


def create_supabase_client() -> Client:
    """Create a client using only the public anon/publishable key."""
    url = os.environ.get("SUPABASE_URL", "").strip()
    key = os.environ.get("SUPABASE_KEY", "").strip()
    if not url or not key:
        raise ValueError("Supabase environment variables are missing")
    if key.startswith("sb_secret_") or _is_service_role_jwt(key):
        raise ValueError("A service role key must never be used by this application")
    return create_client(url, key)


def _is_service_role_jwt(key: str) -> bool:
    """Reject legacy JWT service-role keys without logging or exposing the value."""
    try:
        payload = key.split(".")[1]
        decoded = base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4))
        return json.loads(decoded).get("role") == "service_role"
    except (IndexError, ValueError, json.JSONDecodeError):
        return False
