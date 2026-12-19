"""گزارش منبع ورود کاربران (مارکتینگ).

ربات منبع هر کاربر جدید را از پارامتر /start در جدول user_acquisition و
هر کلیک روی لینک را در start_events می‌نویسد. لینک‌های کمپین در پنل ساخته می‌شوند.
"""
from __future__ import annotations

import logging
import re

from django.conf import settings
from django.db import connection

from .models import MarketingCampaign

logger = logging.getLogger(__name__)

# همان DDL ربات (falconvpn_bot/database.py: ACQUISITION_SCHEMA_SQL)
ACQUISITION_DDL = [
    """
    CREATE TABLE IF NOT EXISTS user_acquisition (
        user_id INTEGER PRIMARY KEY,
        source_kind TEXT NOT NULL,
        campaign_code TEXT NULL,
        referrer_id INTEGER NULL,
        start_payload TEXT NULL,
        created_at TEXT DEFAULT (datetime('now','localtime'))
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_acq_kind ON user_acquisition(source_kind)",
    "CREATE INDEX IF NOT EXISTS idx_acq_campaign ON user_acquisition(campaign_code)",
    """
    CREATE TABLE IF NOT EXISTS start_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        source_kind TEXT NOT NULL,
        campaign_code TEXT NULL,
        start_payload TEXT NULL,
        is_new_user INTEGER NOT NULL DEFAULT 0,
        created_at TEXT DEFAULT (datetime('now','localtime'))
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_start_events_campaign ON start_events(campaign_code, created_at)",
    "CREATE INDEX IF NOT EXISTS idx_start_events_created ON start_events(created_at)",
]

CODE_RE = re.compile(r"^[a-z][a-z0-9_-]{1,39}$")
RESERVED_CODES = {"ref", "src", "gift5", "start", "admin"}

PERIOD_CHOICES = [(1, "امروز"), (7, "۷ روز اخیر"), (30, "۳۰ روز اخیر"), (90, "۹۰ روز اخیر"), (0, "همهٔ زمان‌ها")]
DEFAULT_PERIOD = 30
DAILY_MAX_DAYS = 30

# کلید منبع → (عنوان، رنگ)
SOURCE_META: dict[str, tuple[str, str]] = {
    "telegram_channel": ("کانال / گروه تلگرام", "#229ED9"),
    "telegram_ads": ("تبلیغات تلگرام", "#0B6FA4"),
    "google": ("گوگل (جستجو و سئو)", "#34A853"),
    "google_ads": ("تبلیغات گوگل", "#FBBC05"),
    "instagram": ("اینستاگرام", "#E1306C"),
    "youtube": ("یوتیوب", "#FF0000"),
    "website": ("وب‌سایت", "#6366F1"),
    "influencer": ("اینفلوئنسر / پیج تبلیغاتی", "#A855F7"),
    "sms": ("پیامک", "#14B8A6"),
    "other": ("سایر کمپین‌ها", "#64748B"),
    "referral": ("دعوت دوستان (لینک رفرال)", "#F97316"),
    "direct": ("مستقیم / جستجو در تلگرام", "#1E293B"),
    "gift": ("لینک هدیه", "#EC4899"),
    "unknown_campaign": ("لینک تعریف‌نشده در پنل", "#94A3B8"),
    "invalid": ("پارامتر نامعتبر", "#A8A29E"),
    "legacy": ("قبل از فعال‌سازی ردیابی", "#B8C2D0"),
}


def source_label(key: str) -> str:
    return SOURCE_META.get(key, SOURCE_META["other"])[0]


def source_color(key: str) -> str:
    return SOURCE_META.get(key, SOURCE_META["other"])[1]


def ensure_acquisition_schema() -> None:
    """اگر پنل قبل از ربات جدید بالا بیاید، جدول‌ها خالی ساخته می‌شوند تا صفحه خطا ندهد."""
    try:
        with connection.cursor() as cur:
            for ddl in ACQUISITION_DDL:
                cur.execute(ddl)
    except Exception:
        logger.exception("ساخت جداول منبع ورود ناموفق بود")


def bot_username() -> str:
    return (getattr(settings, "BOT_USERNAME", "") or "FalconVPNs_bot").lstrip("@").strip()


def campaign_link(code: str) -> str:
    return f"https://t.me/{bot_username()}?start=src_{code}"


def normalize_code(raw: str) -> str:
    code = (raw or "").strip().lower()
    if code.startswith("src_") or code.startswith("src-"):
        code = code[4:]
    return code


def validate_code(code: str) -> str | None:
    """خطای فارسی یا None."""
    if not CODE_RE.fullmatch(code or ""):
        return "کد باید ۲ تا ۴۰ کاراکتر، با حرف انگلیسی شروع شود و فقط شامل حروف کوچک انگلیسی، عدد، _ یا - باشد."
    if code in RESERVED_CODES or code.startswith("gift5"):
        return "این کد رزرو شده است؛ کد دیگری انتخاب کنید."
    if MarketingCampaign.objects.filter(code=code).exists():
        return "کمپینی با این کد از قبل وجود دارد."
    return None


def resolve_source(kind: str | None, code: str | None, campaigns: dict) -> str:
    if not kind:
        return "legacy"
    if kind == "campaign":
        camp = campaigns.get(code or "")
        return camp.channel if camp else "unknown_campaign"
    if kind == "other":
        return "invalid"
    if kind in {"referral", "direct", "gift"}:
        return kind
    return "invalid"


def normalize_period(raw) -> int:
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return DEFAULT_PERIOD
    return value if value in {p for p, _ in PERIOD_CHOICES} else DEFAULT_PERIOD


def _since_clause(days: int, column: str) -> tuple[str, list]:
    """فیلتر زمانی روی ستون‌های متنی SQLite که با ساعت محلی سرور نوشته شده‌اند."""
    if days <= 0:
        return "1=1", []
    if days == 1:
        return f"{column} >= datetime('now','localtime','start of day')", []
    return f"{column} >= datetime('now','localtime','start of day', %s)", [f"-{days - 1} days"]


def _pct(part: int, whole: int) -> float:
    return round(part * 100.0 / whole, 1) if whole else 0.0


_PAID_BY_USER = """
    SELECT user_id, SUM(amount) AS revenue, COUNT(*) AS paid_orders
    FROM orders
    WHERE status = 'paid' AND amount > 0
    GROUP BY user_id
"""


def build_report(days: int, source_filter: str = "", recent_limit: int = 50) -> dict:
    ensure_acquisition_schema()
    campaigns = {c.code: c for c in MarketingCampaign.objects.all()}
    since_sql, since_params = _since_clause(days, "u.created_at")

    with connection.cursor() as cur:
        cur.execute(
            f"""
            SELECT a.source_kind, a.campaign_code,
                   COUNT(*) AS users,
                   SUM(CASE WHEN p.user_id IS NOT NULL THEN 1 ELSE 0 END) AS buyers,
                   COALESCE(SUM(p.revenue), 0) AS revenue
            FROM users u
            LEFT JOIN user_acquisition a ON a.user_id = u.user_id
            LEFT JOIN ({_PAID_BY_USER}) p ON p.user_id = u.user_id
            WHERE {since_sql}
            GROUP BY a.source_kind, a.campaign_code
            """,
            since_params,
        )
        grouped = cur.fetchall()

    by_source: dict[str, dict] = {}
    by_code: dict[str, dict] = {}
    total = buyers_total = revenue_total = 0
    for kind, code, users, buyers, revenue in grouped:
        users, buyers, revenue = int(users or 0), int(buyers or 0), int(revenue or 0)
        key = resolve_source(kind, code, campaigns)
        row = by_source.setdefault(key, {"key": key, "users": 0, "buyers": 0, "revenue": 0})
        row["users"] += users
        row["buyers"] += buyers
        row["revenue"] += revenue
        total += users
        buyers_total += buyers
        revenue_total += revenue
        if kind == "campaign" and code:
            c = by_code.setdefault(code, {"users": 0, "buyers": 0, "revenue": 0})
            c["users"] += users
            c["buyers"] += buyers
            c["revenue"] += revenue

    sources = sorted(by_source.values(), key=lambda r: (-r["users"], r["key"]))
    for row in sources:
        row["label"] = source_label(row["key"])
        row["color"] = source_color(row["key"])
        row["share"] = _pct(row["users"], total)
        row["conversion"] = _pct(row["buyers"], row["users"])

    legacy = by_source.get("legacy", {}).get("users", 0)
    tracked = total - legacy
    top = next((r for r in sources if r["key"] != "legacy"), None)

    return {
        "days": days,
        "total": total,
        "tracked": tracked,
        "tracked_share": _pct(tracked, total),
        "legacy": legacy,
        "buyers": buyers_total,
        "conversion": _pct(buyers_total, total),
        "revenue": revenue_total,
        "top_source": top,
        "sources": sources,
        "campaigns": _campaign_rows(days, campaigns, by_code),
        "daily": _daily_rows(days, campaigns),
        "recent": _recent_rows(days, campaigns, source_filter, recent_limit),
        "source_filter": source_filter,
        "source_filter_label": source_label(source_filter) if source_filter else "",
    }


def _campaign_rows(days: int, campaigns: dict, by_code: dict) -> list[dict]:
    since_sql, since_params = _since_clause(days, "created_at")
    with connection.cursor() as cur:
        cur.execute(
            f"""
            SELECT campaign_code, COUNT(*) AS clicks,
                   SUM(CASE WHEN is_new_user = 0 THEN 1 ELSE 0 END) AS returning_clicks
            FROM start_events
            WHERE source_kind = 'campaign' AND campaign_code IS NOT NULL AND {since_sql}
            GROUP BY campaign_code
            """,
            since_params,
        )
        clicks = {code: (int(c or 0), int(r or 0)) for code, c, r in cur.fetchall()}

    rows: list[dict] = []
    seen: set[str] = set()
    for code in list(campaigns) + sorted(set(by_code) | set(clicks)):
        if code in seen:
            continue
        seen.add(code)
        camp = campaigns.get(code)
        stats = by_code.get(code, {"users": 0, "buyers": 0, "revenue": 0})
        n_clicks, n_returning = clicks.get(code, (0, 0))
        channel = camp.channel if camp else "unknown_campaign"
        rows.append(
            {
                "campaign": camp,
                "code": code,
                "title": camp.title if camp else "تعریف‌نشده",
                "channel": channel,
                "channel_label": source_label(channel),
                "color": source_color(channel),
                "link": campaign_link(code),
                "users": stats["users"],
                "buyers": stats["buyers"],
                "revenue": stats["revenue"],
                "conversion": _pct(stats["buyers"], stats["users"]),
                "clicks": n_clicks,
                "returning": n_returning,
            }
        )
    rows.sort(key=lambda r: (r["campaign"] is None, -r["users"], -r["clicks"]))
    return rows


def _daily_rows(days: int, campaigns: dict) -> list[dict]:
    span = DAILY_MAX_DAYS if days <= 0 else min(days, DAILY_MAX_DAYS)
    since_sql, since_params = _since_clause(span, "u.created_at")
    with connection.cursor() as cur:
        cur.execute(
            f"""
            SELECT date(u.created_at) AS day, a.source_kind, a.campaign_code, COUNT(*)
            FROM users u
            LEFT JOIN user_acquisition a ON a.user_id = u.user_id
            WHERE {since_sql}
            GROUP BY day, a.source_kind, a.campaign_code
            ORDER BY day DESC
            """,
            since_params,
        )
        raw = cur.fetchall()

    per_day: dict[str, dict[str, int]] = {}
    for day, kind, code, count in raw:
        if not day:
            continue
        key = resolve_source(kind, code, campaigns)
        bucket = per_day.setdefault(day, {})
        bucket[key] = bucket.get(key, 0) + int(count or 0)

    peak = max((sum(b.values()) for b in per_day.values()), default=0)
    rows = []
    for day in sorted(per_day, reverse=True):
        bucket = per_day[day]
        day_total = sum(bucket.values())
        segments = [
            {
                "key": key,
                "label": source_label(key),
                "color": source_color(key),
                "count": count,
                "width": _pct(count, peak),
            }
            for key, count in sorted(bucket.items(), key=lambda kv: -kv[1])
        ]
        rows.append({"day": day, "total": day_total, "segments": segments})
    return rows


def _recent_rows(days: int, campaigns: dict, source_filter: str, limit: int) -> list[dict]:
    since_sql, since_params = _since_clause(days, "u.created_at")
    with connection.cursor() as cur:
        cur.execute(
            f"""
            SELECT u.user_id, u.first_name, u.username, u.created_at,
                   a.source_kind, a.campaign_code, a.referrer_id, a.start_payload,
                   COALESCE(p.revenue, 0), COALESCE(p.paid_orders, 0)
            FROM users u
            LEFT JOIN user_acquisition a ON a.user_id = u.user_id
            LEFT JOIN ({_PAID_BY_USER}) p ON p.user_id = u.user_id
            WHERE {since_sql}
            ORDER BY u.created_at DESC, u.user_id DESC
            """,
            since_params,
        )
        rows = []
        for uid, first_name, username, created_at, kind, code, ref_id, payload, revenue, paid in cur:
            key = resolve_source(kind, code, campaigns)
            if source_filter and key != source_filter:
                continue
            camp = campaigns.get(code or "")
            rows.append(
                {
                    "user_id": uid,
                    "name": first_name or username or str(uid),
                    "username": username,
                    "created_at": created_at,
                    "source": key,
                    "source_label": source_label(key),
                    "color": source_color(key),
                    "campaign_code": code,
                    "campaign_title": camp.title if camp else "",
                    "referrer_id": ref_id,
                    "payload": payload,
                    "revenue": int(revenue or 0),
                    "paid_orders": int(paid or 0),
                }
            )
            if len(rows) >= limit:
                break
    return rows


def user_source(user_id: int) -> dict:
    """برای صفحهٔ جزئیات کاربر."""
    ensure_acquisition_schema()
    with connection.cursor() as cur:
        cur.execute(
            """
            SELECT source_kind, campaign_code, referrer_id, start_payload, created_at
            FROM user_acquisition WHERE user_id = %s
            """,
            [int(user_id)],
        )
        row = cur.fetchone()
    if not row:
        return {"key": "legacy", "label": source_label("legacy"), "color": source_color("legacy")}
    kind, code, ref_id, payload, created_at = row
    campaigns = {code: c for c in MarketingCampaign.objects.filter(code=code)} if code else {}
    key = resolve_source(kind, code, campaigns)
    camp = campaigns.get(code or "")
    return {
        "key": key,
        "label": source_label(key),
        "color": source_color(key),
        "campaign_code": code,
        "campaign_title": camp.title if camp else "",
        "referrer_id": ref_id,
        "payload": payload,
        "created_at": created_at,
    }
