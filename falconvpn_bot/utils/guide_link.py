"""ساخت لینک امضاشدهٔ صفحه راهنمای اتصال (مشترک با پنل Django)."""
from __future__ import annotations

import base64
import hashlib
import hmac

from config import GUIDE_SECRET, PUBLIC_GUIDE_BASE


def _b64(payload: bytes) -> str:
    return base64.urlsafe_b64encode(payload).decode().rstrip("=")


def _sign(payload: str) -> str:
    return hmac.new(
        GUIDE_SECRET.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256
    ).hexdigest()[:20]


def make_guide_token(username: str) -> str:
    payload = _b64((username or "").strip().encode("utf-8"))
    return f"{payload}.{_sign(payload)}"


def read_guide_token(token: str) -> str | None:
    try:
        payload, signature = (token or "").split(".", 1)
    except ValueError:
        return None
    if not payload or not hmac.compare_digest(_sign(payload), signature):
        return None
    try:
        padded = payload + "=" * (-len(payload) % 4)
        return base64.urlsafe_b64decode(padded.encode()).decode("utf-8")
    except Exception:
        return None


def guide_url(username: str) -> str:
    return f"{PUBLIC_GUIDE_BASE}/s/{make_guide_token(username)}/"
