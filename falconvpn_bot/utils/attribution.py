"""تشخیص منبع ورود کاربر از پارامتر دیپ‌لینک /start.

لینک‌های ردیابی پنل به شکل https://t.me/<bot>?start=src_<code> ساخته می‌شوند.
تلگرام جز همین پارامتر هیچ اطلاعی از مبدأ کاربر به ربات نمی‌دهد.
"""
from __future__ import annotations

import re

KIND_CAMPAIGN = "campaign"
KIND_REFERRAL = "referral"
KIND_GIFT = "gift"
KIND_DIRECT = "direct"
KIND_OTHER = "other"

# تلگرام پارامتر start را حداکثر ۶۴ کاراکتر می‌پذیرد
MAX_PAYLOAD_LEN = 64

# باید با handlers.start._parse_referrer یکی بماند
_REFERRAL_RE = re.compile(r"(?:ref[_-]?)?(\d{5,15})", re.I)
_CAMPAIGN_RE = re.compile(r"[a-z][a-z0-9_-]{0,59}", re.I)
_CAMPAIGN_PREFIXES = ("src_", "src-")


def classify_start_payload(payload: str | None, user_id: int) -> dict:
    raw = (payload or "").strip()[:MAX_PAYLOAD_LEN]
    result = {"kind": KIND_DIRECT, "code": None, "referrer_id": None, "payload": raw or None}
    if not raw:
        return result
    if raw.lower().startswith("gift5_"):
        result["kind"] = KIND_GIFT
        return result
    ref = _REFERRAL_RE.fullmatch(raw)
    if ref:
        referrer_id = int(ref.group(1))
        if referrer_id != int(user_id):
            result["kind"] = KIND_REFERRAL
            result["referrer_id"] = referrer_id
        return result
    code = raw[4:] if raw.lower().startswith(_CAMPAIGN_PREFIXES) else raw
    if _CAMPAIGN_RE.fullmatch(code):
        result["kind"] = KIND_CAMPAIGN
        result["code"] = code.lower()
        return result
    result["kind"] = KIND_OTHER
    return result


def extract_start_payload(text: str | None) -> str | None:
    """متن پیام اگر دستور /start باشد پارامترش را برمی‌گرداند ('' یعنی بدون پارامتر)."""
    parts = (text or "").strip().split(maxsplit=1)
    if not parts:
        return None
    command = parts[0].split("@", 1)[0].lower()
    if command != "/start":
        return None
    return parts[1].strip() if len(parts) > 1 else ""
