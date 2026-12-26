"""Environment-configured staff authentication for the RELAY prototype.

Set RELAY_STAFF_TOKENS to a JSON object mapping opaque bearer tokens to
{"actor": "...", "role": "admin|coordinator|operator|verifier|viewer"}.
Never commit tokens. In production, missing configuration fails closed.
"""
import hmac
import json
import os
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
        if not isinstance(token, str) or len(token) < 24 or not isinstance(profile, dict):
            raise HTTPException(status_code=503, detail="Staff token entries are invalid")
        if profile.get("role") not in VALID_ROLES or not isinstance(profile.get("actor"), str) or not profile["actor"].strip():
            raise HTTPException(status_code=503, detail="Staff token profile requires actor and valid role")
    return parsed


def current_staff(authorization: str | None = Header(default=None)) -> dict:
    configured = _configured_tokens()
    if not configured:
        if os.getenv("RELAY_ENV", "development").lower() == "production":
            raise HTTPException(status_code=503, detail="Staff authentication is not configured")
        return {"actor": "demo-operator", "role": "admin", "demo": True}
    scheme, _, supplied = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or not supplied:
        raise HTTPException(status_code=401, detail="Staff bearer token required")
    for token, profile in configured.items():
        if hmac.compare_digest(token, supplied):
            return {"actor": profile["actor"], "role": profile["role"], "demo": False}
    raise HTTPException(status_code=401, detail="Invalid staff token")


def require_roles(*roles: str) -> Callable:
    allowed = set(roles) | {"admin"}
    def dependency(staff: dict = Depends(current_staff)) -> dict:
        if staff["role"] not in allowed:
            raise HTTPException(status_code=403, detail="Your staff role cannot perform this action")
        return staff
    return dependency
