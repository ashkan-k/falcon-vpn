"""ارسال پیام تلگرام + لاگ تحویل برای مانیتورینگ."""
from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request
from typing import Any

from django.conf import settings

logger = logging.getLogger(__name__)


def _preview(text: str, limit: int = 220) -> str:
    cleaned = (text or "").replace("\n", " ").strip()
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 1] + "…"


def _parse_telegram_error(exc: BaseException) -> str:
    if isinstance(exc, urllib.error.HTTPError):
        try:
            body = exc.read().decode("utf-8", "replace")
            data = json.loads(body)
            desc = (data.get("description") or "").strip()
            code = data.get("error_code")
            if desc and code:
                return f"{code}: {desc}"
            if desc:
                return desc
            return body[:400] or f"HTTP {exc.code}"
        except Exception:
            return f"HTTP {getattr(exc, 'code', '?')}"
    if isinstance(exc, urllib.error.URLError):
        reason = getattr(exc, "reason", None)
        return f"URLError: {reason or exc}"
    return f"{type(exc).__name__}: {exc}"


def telegram_send_raw(chat_id: int, text: str, *, parse_mode: str = "HTML") -> tuple[bool, str]:
    """ارسال خام به Telegram API. خروجی: (موفق؟، متن خطا)."""
    token = getattr(settings, "BOT_TOKEN", "") or ""
    if not token:
        return False, "BOT_TOKEN تنظیم نشده"
    try:
        payload = json.dumps(
            {
                "chat_id": int(chat_id),
                "text": text,
                "parse_mode": parse_mode,
                "disable_web_page_preview": True,
            },
            ensure_ascii=False,
        ).encode("utf-8")
        req = urllib.request.Request(
            f"https://api.telegram.org/bot{token}/sendMessage",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode("utf-8", "replace")
            if resp.status != 200:
                return False, f"HTTP {resp.status}: {raw[:300]}"
            data = json.loads(raw) if raw else {}
            if not data.get("ok", True):
                desc = data.get("description") or raw[:300]
                code = data.get("error_code")
                return False, f"{code}: {desc}" if code else str(desc)
            return True, ""
    except Exception as exc:
        return False, _parse_telegram_error(exc)


def log_outbound(
    *,
    user_id: int,
    ok: bool,
    error: str = "",
    kind: str = "direct",
    actor: str = "",
    text: str = "",
    batch: Any | None = None,
) -> None:
    try:
        from .models import OutboundMessageLog

        OutboundMessageLog.objects.create(
            batch=batch,
            user_id=int(user_id),
            kind=kind,
            actor=(actor or "")[:64],
            status="ok" if ok else "fail",
            error=(error or "")[:512],
            text_preview=_preview(text),
        )
    except Exception:
        logger.exception("ثبت لاگ پیام خروجی ناموفق بود user=%s", user_id)


def create_batch(
    *,
    kind: str,
    audience: str,
    actor: str,
    text: str,
    total: int = 0,
) -> Any:
    from .models import OutboundMessageBatch

    return OutboundMessageBatch.objects.create(
        kind=kind,
        audience=audience or "",
        actor=(actor or "")[:64],
        text=text or "",
        total=int(total or 0),
    )


def finish_batch(batch: Any, sent: int, failed: int) -> None:
    if not batch:
        return
    try:
        batch.sent = int(sent)
        batch.failed = int(failed)
        batch.total = int(sent) + int(failed)
        batch.save(update_fields=["sent", "failed", "total"])
    except Exception:
        logger.exception("به‌روزرسانی batch #%s ناموفق بود", getattr(batch, "id", "?"))


def telegram_send(
    chat_id: int,
    text: str,
    *,
    kind: str = "direct",
    actor: str = "",
    batch: Any | None = None,
    parse_mode: str = "HTML",
) -> bool:
    """ارسال + لاگ. برای سازگاری با کدهای قبلی فقط bool برمی‌گرداند."""
    ok, error = telegram_send_raw(int(chat_id), text, parse_mode=parse_mode)
    log_outbound(
        user_id=int(chat_id),
        ok=ok,
        error=error,
        kind=kind,
        actor=actor,
        text=text,
        batch=batch,
    )
    return ok
