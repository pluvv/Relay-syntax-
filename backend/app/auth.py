"""Environment-configured staff authentication for the RELAY prototype.

Set RELAY_STAFF_TOKENS to a JSON object mapping opaque bearer tokens to
{"actor": "...", "role": "admin|coordinator|operator|verifier|viewer"}.
Never commit tokens. In production, missing configuration fails closed.
"""
import hmac
import json
import os
import re
from datetime import datetime, timezone
from typing import Callable
from fastapi import Depends, Header, HTTPException


VALID_ROLES = {"admin", "coordinator", "operator", "verifier", "viewer"}


def _configured_tokens() -> dict:
    raw = os.getenv("RELAY_STAFF_TOKENS", "").strip()
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=503, detail="Staff authentication configuration is invalid") from exc
    if not isinstance(parsed, dict):
        raise HTTPException(status_code=503, detail="Staff authentication configuration must be an object")
    for token, profile in parsed.items():
        if not isinstance(token, str) or not 32 <= len(token) <= 256 or any(char.isspace() for char in token) or not isinstance(profile, dict):
            raise HTTPException(status_code=503, detail="Staff token entries are invalid")
        if (profile.get("role") not in VALID_ROLES or not isinstance(profile.get("actor"), str)
                or not 1 <= len(profile["actor"].strip()) <= 80):
            raise HTTPException(status_code=503, detail="Staff token profile requires actor and valid role")
        expires_at = profile.get("expires_at")
        if expires_at is not None:
            if not isinstance(expires_at, str):
                raise HTTPException(status_code=503, detail="Staff token expiry must be an ISO-8601 timestamp")
            try:
                expiry = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
            except ValueError as exc:
                raise HTTPException(status_code=503, detail="Staff token expiry must be an ISO-8601 timestamp") from exc
            if expiry.tzinfo is None or expiry.utcoffset() is None:
                raise HTTPException(status_code=503, detail="Staff token expiry must include a timezone")
        staff_id = profile.get("staff_id")
        if staff_id is not None and (not isinstance(staff_id, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{1,63}", staff_id)):
            raise HTTPException(status_code=503, detail="Staff IDs must be 2-64 letters, numbers, underscores or hyphens")
    ids = [profile.get("staff_id") or re.sub(r"[^a-z0-9]+", "-", profile["actor"].strip().lower()).strip("-")[:64] for profile in parsed.values()]
    if len(ids) != len(set(ids)):
        raise HTTPException(status_code=503, detail="Each staff member must have a unique staff_id")
    return parsed


def _profile_expired(profile: dict) -> bool:
    value = profile.get("expires_at")
    if value is None:
        return False
    expiry = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return expiry <= datetime.now(timezone.utc)


def current_staff(authorization: str | None = Header(default=None)) -> dict:
    configured = _configured_tokens()
    if not configured:
        if os.getenv("RELAY_ENV", "development").lower() == "production":
            raise HTTPException(status_code=503, detail="Staff authentication is not configured")
        return {"staff_id": "demo-operator", "actor": "demo-operator", "role": "admin", "demo": True}
    scheme, _, supplied = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or not supplied:
        raise HTTPException(status_code=401, detail="Staff bearer token required")
    for token, profile in configured.items():
        if hmac.compare_digest(token, supplied) and not _profile_expired(profile):
            staff_id = profile.get("staff_id") or re.sub(r"[^a-z0-9]+", "-", profile["actor"].strip().lower()).strip("-")[:64]
            return {"staff_id": staff_id, "actor": profile["actor"], "role": profile["role"], "demo": False}
    raise HTTPException(status_code=401, detail="Invalid staff token")


def require_roles(*roles: str) -> Callable:
    allowed = set(roles) | {"admin"}
    def dependency(staff: dict = Depends(current_staff)) -> dict:
        if staff["role"] not in allowed:
            raise HTTPException(status_code=403, detail="Your staff role cannot perform this action")
        return staff
    return dependency


def staff_directory() -> list[dict]:
    """Return staff identity fields only; never expose bearer tokens."""
    configured = _configured_tokens()
    if not configured:
        if os.getenv("RELAY_ENV", "development").lower() == "production":
            raise HTTPException(status_code=503, detail="Staff authentication is not configured")
        return [{"staff_id": "demo-operator", "actor": "demo-operator", "role": "admin", "assignable": True, "demo": True}]
    members = []
    for profile in configured.values():
        if _profile_expired(profile):
            continue
        staff_id = profile.get("staff_id") or re.sub(r"[^a-z0-9]+", "-", profile["actor"].strip().lower()).strip("-")[:64]
        members.append({"staff_id": staff_id, "actor": profile["actor"], "role": profile["role"],
                        "assignable": profile["role"] in {"admin", "coordinator", "operator"}, "demo": False})
    return sorted(members, key=lambda item: (item["actor"].casefold(), item["staff_id"]))
