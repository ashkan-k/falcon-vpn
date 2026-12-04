"""صفحه عمومی راهنمای اتصال — /s/<token>/"""
from __future__ import annotations

import base64
import hashlib
import hmac
import io
import math
import re
from datetime import datetime
from zoneinfo import ZoneInfo

import qrcode
from django.conf import settings
from django.http import Http404
from django.shortcuts import render

from .jalali import format_jalali
from .marzban import pick_direct_link
from .models import Order, Plan, VpnServer
from .services import client_for

TEHRAN = ZoneInfo("Asia/Tehran")

STATUS_LABELS = {
    "active": ("فعال", "ok"),
    "disabled": ("غیرفعال موقت", "off"),
    "limited": ("حجم تمام شده", "warn"),
    "expired": ("منقضی شده", "bad"),
    "on_hold": ("معلق", "warn"),
}


def _secret() -> str:
    return str(getattr(settings, "GUIDE_SECRET", "") or "falcon-guide-dev-secret")


def _sign(payload: str) -> str:
    return hmac.new(
        _secret().encode("utf-8"), payload.encode("utf-8"), hashlib.sha256
    ).hexdigest()[:20]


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


def _order_for(username: str):
    match = re.match(r"falcon_(\d+)_.+", username or "")
    if not match:
        return None
    user_id = int(match.group(1))
    rows = Order.objects.filter(user_id=user_id, status="paid").order_by("-id")[:100]
    for order in rows:
        if (order.renew_username or "").strip() == username:
            return order
        if order.config_name and username == f"falcon_{user_id}_{order.config_name}":
            return order
        if order.config_name and username.startswith(f"falcon_{user_id}_{order.config_name}"):
            return order
    return rows[0] if rows else None


def _qr_data_uri(payload: str) -> str:
    image = qrcode.make(payload)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()


def _gb(value) -> str:
    number = round(float(value or 0) / (1024**3), 2)
    text = f"{number:.2f}".rstrip("0").rstrip(".")
    text = text.replace(".", "٫")
    return text.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def service_guide(request, token: str):
    username = read_guide_token(token)
    if not username or not username.startswith("falcon_"):
        raise Http404("لینک راهنما معتبر نیست")

    order = _order_for(username)
    server = None
    if order and order.server_id:
        server = VpnServer.objects.filter(id=order.server_id).first()

    client = client_for(server)
    data = client.get_user(username) if client.configured else None

    plan = Plan.objects.filter(id=order.plan_name).first() if order else None
    direct_link = pick_direct_link(data or {})

    used = int((data or {}).get("used_traffic") or 0)
    limit = int((data or {}).get("data_limit") or 0)
    used_gb = round(used / (1024**3), 2)
    limit_gb = round(limit / (1024**3), 2) if limit else 0
    remaining_bytes = max(0, limit - used) if limit else None
    percent = int(round(min(100.0, used / limit * 100))) if limit else 0

    expire_ts = int((data or {}).get("expire") or 0)
    expire_dt = datetime.fromtimestamp(expire_ts, tz=TEHRAN) if expire_ts else None
    days = (
        max(0, int(math.ceil((expire_ts - datetime.now(tz=TEHRAN).timestamp()) / 86400)))
        if expire_ts
        else None
    )

    raw_status = str((data or {}).get("status") or ("active" if data else ""))
    status_label, status_class = STATUS_LABELS.get(
        raw_status, ("نامشخص", "warn")
    )
    online = (data or {}).get("online_at")
    location = ""
    if server:
        location = server.location or server.name

    context = {
        "username": username,
        "status_label": status_label,
        "status_class": status_class,
        "online": bool(online),
        "data_ok": bool(data),
        "used_gb": _gb(used),
        "limit_gb": _gb(limit) if limit else "۰",
        "remaining_gb": _gb(remaining_bytes) if remaining_bytes is not None else "",
        "percent": str(percent).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")),
        "unlimited": limit == 0,
        "days": str(days).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))
        if days is not None
        else "—",
        "expire_text": (
            format_jalali(expire_dt, isolate=False, sqlite_local=False) if expire_dt else "—"
        ),
        "plan_name": plan.name if plan else (order.plan_name if order else "سرویس فعلی"),
        "location": location,
        "link": direct_link or "",
        "qr": _qr_data_uri(direct_link) if direct_link else "",
        "support": "FalconVPN_Support",
        "refreshed": format_jalali(
            datetime.now(tz=TEHRAN), isolate=False, sqlite_local=False
        ),
    }
    return render(request, "guide/service.html", context)
