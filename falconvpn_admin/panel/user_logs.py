"""جمع‌آوری متادیتای قابل‌ثبت کاربر برای صفحهٔ لاگ‌ها.

VPN محتوای HTTPS را نمی‌بیند. این ماژول فقط دادهٔ عملیاتی موجود را می‌خواند:
پروفایل ربات، کیف پول، دعوت، سفارش، پرداخت، پیام، وضعیت Marzban، مصرف،
و در صورت وجود فایل access log، دامنه/IP مقصد — نه URL کامل و نه محتوای صفحه.
"""
from __future__ import annotations

import logging
import re
import sqlite3
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from django.conf import settings
from django.db import connection

from .jalali import format_jalali
from .models import (
    AlertLog,
    AuditLog,
    BotUser,
    Invoice,
    Order,
    OutboundMessageLog,
    Payment,
    Refund,
    Ticket,
    TicketMessage,
    UserNote,
    UserTag,
)

logger = logging.getLogger(__name__)

ONLINE_WINDOW = timedelta(minutes=3)
BYTES_GB = 1024 ** 3

# فیلدهایی که عمداً نمایش داده نمی‌شوند
_SECRET_KEYS = {
    "uuid",
    "password",
    "proxies",
    "links",
    "subscription_url",
    "subscription_token",
    "token",
}

_SQLITE_SAFE_USER_KEYS = (
    "username",
    "status",
    "used_traffic",
    "lifetime_used_traffic",
    "data_limit",
    "expire",
    "created_at",
    "online_at",
    "sub_updated_at",
    "sub_revoked_at",
    "sub_last_user_agent",
    "data_limit_reset_strategy",
    "note",
    "admin_id",
    "last_status_change",
    "on_hold_timeout",
    "on_hold_expire_duration",
    "auto_delete_in_days",
    "edit_at",
)

FIELD_CATALOG: list[dict[str, str]] = [
    {
        "group": "ربات / پنل",
        "name": "آیدی تلگرام، یوزرنیم، نام، تاریخ عضویت، ادمین بودن",
        "available": "yes",
        "note": "از جدول users ربات",
    },
    {
        "group": "ربات / پنل",
        "name": "مسدودی، تست رایگان، اعتبار تست، معرف، درصد دعوت اختصاصی",
        "available": "yes",
        "note": "فعالیت داخل ربات، نه ترافیک VPN",
    },
    {
        "group": "ربات / پنل",
        "name": "موجودی کیف پول و گردش حساب کیف پول",
        "available": "partial",
        "note": "اگر جدول wallet_transactions در دیتابیس ربات باشد",
    },
    {
        "group": "ربات / پنل",
        "name": "لیست دعوت‌شدگان و پاداش دعوت از خرید",
        "available": "partial",
        "note": "اگر جدول referral_rewards موجود باشد",
    },
    {
        "group": "ربات / پنل",
        "name": "هدیه حجمی کمپین (وضعیت، گیگ، زمان دریافت)",
        "available": "partial",
        "note": "توکن هدیه نمایش داده نمی‌شود",
    },
    {
        "group": "ربات / پنل",
        "name": "سفارش‌ها: پلن، مبلغ، وضعیت، روش پرداخت، نوع، تعداد، حجم اضافه، تخفیف، نام کانفیگ، یادداشت رسید/ادمین، بررسی‌کننده",
        "available": "yes",
        "note": "محتوای تصویر رسید در لاگ نمایش داده نمی‌شود؛ فقط نام فایل",
    },
    {
        "group": "ربات / پنل",
        "name": "پرداخت‌ها، شماره فاکتور، بازگشت وجه",
        "available": "yes",
        "note": "کد پیگیری درگاه و دلیل ریفاند در صورت ثبت",
    },
    {
        "group": "ربات / پنل",
        "name": "پیام‌های خروجی ربات به کاربر",
        "available": "yes",
        "note": "پیش‌نمایش متن ارسال‌شده از پنل/ربات؛ پیام ورودی کاربر ذخیره نمی‌شود مگر تیکت قدیمی",
    },
    {
        "group": "ربات / پنل",
        "name": "یادداشت ادمین، برچسب، تیکت و متن پیام تیکت",
        "available": "yes",
        "note": "فقط رویدادهای ثبت‌شده در دیتابیس پنل",
    },
    {
        "group": "ربات / پنل",
        "name": "هشدار حجم/انقضا ارسال‌شده و اقدام ادمین روی همین کاربر",
        "available": "yes",
        "note": "از panel_alertlog و گزارش فعالیت",
    },
    {
        "group": "Marzban",
        "name": "وضعیت اشتراک، حجم مصرف فعلی و کل عمر، سقف، انقضا، تاریخ ساخت",
        "available": "yes",
        "note": "از API کاربر",
    },
    {
        "group": "Marzban",
        "name": "آخرین آنلاین (online_at) و تشخیص آنلاین تقریبی ۳ دقیقه‌ای",
        "available": "yes",
        "note": "زمان آخرین اتصال دیده‌شده؛ تاریخچهٔ هر وصل/قطع جدا ذخیره نمی‌شود",
    },
    {
        "group": "Marzban",
        "name": "آخرین آپدیت ساب، User-Agent اپ، استراتژی ریست حجم، یادداشت، اینباند",
        "available": "yes",
        "note": "اگر کلاینت لینک ساب را گرفته باشد User-Agent ثبت می‌شود",
    },
    {
        "group": "Marzban",
        "name": "مصرف به تفکیک نود",
        "available": "yes",
        "note": "از /api/user/{username}/usage",
    },
    {
        "group": "Marzban",
        "name": "مصرف ساعتی / نود در دیتابیس مرزبان",
        "available": "partial",
        "note": "اگر جدول user_usage_logs خوانده شود",
    },
    {
        "group": "Marzban",
        "name": "آخرین تغییر وضعیت، معلق بودن، زمان ویرایش اشتراک",
        "available": "partial",
        "note": "اگر دیتابیس SQLite مرزبان برای پنل قابل‌خواندن باشد",
    },
    {
        "group": "Xray",
        "name": "IP ورودی کلاینت هنگام اتصال",
        "available": "partial",
        "note": "فقط اگر access log روشن و قابل‌خواندن باشد",
    },
    {
        "group": "Xray",
        "name": "دامنه یا IP مقصد اتصال و پورت",
        "available": "partial",
        "note": "با sniffing معمولاً SNI مثل instagram.com؛ ناقص است و URL کامل نیست",
    },
    {
        "group": "Xray",
        "name": "اینباند / مسیر اتصال و قبول/رد شدن",
        "available": "partial",
        "note": "از تگ لاگ، مثلاً VLESS_REALITY_443",
    },
    {
        "group": "Xray",
        "name": "پرتکرارترین دامنه‌های مقصد در نمونه لاگ",
        "available": "partial",
        "note": "شمارش روی همان تکهٔ آخر access log",
    },
    {
        "group": "غیرقابل ثبت",
        "name": "آدرس کامل صفحه، کوئری جستجو، چت، فایل، پسورد سایت‌ها",
        "available": "no",
        "note": "ترافیک HTTPS رمز است؛ VPN محتوا را باز نمی‌کند",
    },
    {
        "group": "غیرقابل ثبت",
        "name": "تاریخچه مرورگر و اپ‌های گوشی",
        "available": "no",
        "note": "روی دستگاه کاربر است و به سرور نمی‌آید",
    },
    {
        "group": "غیرقابل ثبت",
        "name": "محتوای پیام‌های خصوصی تلگرام کاربر با دیگران",
        "available": "no",
        "note": "ربات فقط گفتگوی داخل خود ربات/تیکت را می‌بیند",
    },
    {
        "group": "غیرقابل ثبت",
        "name": "UUID کانفیگ، لینک vless، توکن ساب، رمز پروکسی",
        "available": "no",
        "note": "عمداً در این صفحه نشان داده نمی‌شود",
    },
]


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _bytes_label(value: Any) -> str:
    try:
        n = int(value or 0)
    except (TypeError, ValueError):
        return "—"
    if n < 1024:
        return f"{n} B"
    if n < 1024 ** 2:
        return f"{n / 1024:.1f} KB"
    if n < BYTES_GB:
        return f"{n / (1024 ** 2):.2f} MB"
    return f"{n / BYTES_GB:.2f} GB"


def _parse_dt(value: Any) -> datetime | None:
    if value in (None, "", 0, "0"):
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if isinstance(value, (int, float)):
        ts = float(value)
        if ts > 1e12:
            ts /= 1000.0
        try:
            return datetime.fromtimestamp(ts, tz=timezone.utc)
        except (OverflowError, OSError, ValueError):
            return None
    text = str(value).strip().replace("Z", "+00:00")
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text)
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _when(value: Any, *, sqlite_local: bool = False) -> str:
    if value in (None, ""):
        return "—"
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        parsed = _parse_dt(value)
        if parsed is not None:
            return format_jalali(parsed, sqlite_local=False)
    return format_jalali(value, sqlite_local=sqlite_local)


def is_currently_online(online_at: Any) -> bool:
    parsed = _parse_dt(online_at)
    if parsed is None:
        return False
    return _now() - parsed <= ONLINE_WINDOW


def usernames_for_user(user: BotUser) -> list[str]:
    names: list[str] = []
    seen: set[str] = set()

    def add(raw: Any) -> None:
        value = str(raw or "").strip()
        if not value or value in seen:
            return
        seen.add(value)
        names.append(value)

    add(user.marzban_username)
    try:
        orders = Order.objects.filter(user_id=user.user_id)
    except Exception:
        logger.exception("خواندن سفارش‌ها برای نام کانفیگ ناموفق بود")
        orders = []
    for order in orders:
        add(order.renew_username)
        for name in order.config_names_list:
            add(name)
    return names


def _safe_user_payload(data: dict | None) -> dict:
    if not data:
        return {}
    out = {}
    for key, value in data.items():
        if key in _SECRET_KEYS or key == "id":
            continue
        out[key] = value
    return out


def sanitize_sqlite_user(row: dict[str, Any]) -> dict[str, Any]:
    """ردیف کاربر مرزبان را بدون UUID/پروکسی/لینک برمی‌گرداند."""
    out = {}
    for key in _SQLITE_SAFE_USER_KEYS:
        if key in row and row.get(key) not in (None, ""):
            out[key] = row.get(key)
    if "username" not in out and row.get("username"):
        out["username"] = row.get("username")
    return out


def _marzban_db_path() -> Path | None:
    raw = (getattr(settings, "MARZBAN_DB_PATH", "") or "").strip()
    candidates = [raw] if raw else []
    candidates.extend(
        [
            "/var/lib/marzban/db.sqlite3",
            str(Path(settings.BASE_DIR).parent / "data" / "marzban.sqlite3"),
        ]
    )
    for item in candidates:
        path = Path(item)
        if path.is_file():
            return path
    return None


def _xray_log_paths() -> list[Path]:
    raw = (getattr(settings, "XRAY_ACCESS_LOG", "") or "").strip()
    paths = []
    if raw:
        paths.append(Path(raw))
    paths.extend(
        [
            Path("/var/log/xray/access.log"),
            Path("/var/lib/marzban/access.log"),
            Path("/var/lib/marzban/xray-access.log"),
        ]
    )
    seen: set[str] = set()
    result = []
    for path in paths:
        key = str(path)
        if key in seen:
            continue
        seen.add(key)
        if path.is_file():
            result.append(path)
    return result


def read_marzban_sqlite(usernames: list[str]) -> dict[str, Any]:
    path = _marzban_db_path()
    result: dict[str, Any] = {
        "available": False,
        "path": str(path) if path else "",
        "users": [],
        "usage_rows": [],
        "marzban_ids": [],
        "error": "",
    }
    if not path or not usernames:
        if not path:
            result["error"] = "دیتابیس Marzban روی این ماشین پیدا نشد."
        return result
    try:
        conn = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        placeholders = ",".join("?" for _ in usernames)
        user_rows = conn.execute(
            f"SELECT * FROM users WHERE username IN ({placeholders})",
            usernames,
        ).fetchall()
        users = []
        ids = []
        for row in user_rows:
            raw = {k: row[k] for k in row.keys()}
            try:
                ids.append(int(raw.get("id")))
            except (TypeError, ValueError):
                pass
            item = sanitize_sqlite_user(raw)
            item["_id"] = raw.get("id")
            users.append(item)
        usage_rows = []
        if ids:
            id_ph = ",".join("?" for _ in ids)
            try:
                cols = [
                    r[1]
                    for r in conn.execute("PRAGMA table_info(user_usage_logs)").fetchall()
                ]
                if cols:
                    usage_rows = [
                        dict(r)
                        for r in conn.execute(
                            f"SELECT * FROM user_usage_logs WHERE user_id IN ({id_ph}) "
                            "ORDER BY id DESC LIMIT 200",
                            ids,
                        ).fetchall()
                    ]
            except sqlite3.Error as exc:
                result["error"] = f"usage log: {exc}"
        conn.close()
        result["available"] = True
        result["users"] = users
        result["usage_rows"] = usage_rows
        result["marzban_ids"] = ids
        return result
    except Exception as exc:
        logger.exception("خواندن دیتابیس Marzban ناموفق بود")
        result["error"] = str(exc)
        return result


_ACCESS_RE = re.compile(
    r"^(?P<ts>\d{4}/\d{2}/\d{2}\s+\d{2}:\d{2}:\d{2}(?:\.\d+)?)\s+"
    r"(?:from\s+)?(?P<src>\S+)\s+"
    r"(?P<action>accepted|rejected)\s+"
    r"(?P<dest>\S+)"
    r"(?:.*?\[(?P<route>[^\]]+)\])?"
    r"(?:.*?email:\s*(?P<email>\S+))?",
    re.IGNORECASE,
)


def parse_access_line(line: str) -> dict[str, str] | None:
    text = (line or "").strip()
    if not text:
        return None
    match = _ACCESS_RE.search(text)
    if not match:
        return None
    dest = match.group("dest") or ""
    host = dest
    if dest.startswith("tcp:") or dest.startswith("udp:"):
        host = dest.split(":", 1)[1]
    if host.count(":") == 1:
        host = host.rsplit(":", 1)[0]
    src = match.group("src") or ""
    src_ip = src.rsplit(":", 1)[0] if src.count(":") == 1 else src
    return {
        "time": match.group("ts") or "",
        "source_ip": src_ip,
        "action": match.group("action") or "",
        "destination": host or dest,
        "route": match.group("route") or "",
        "email": match.group("email") or "",
        "raw": text[:300],
    }


def _email_matches(email: str, usernames: list[str], user_ids: list[int]) -> bool:
    value = (email or "").strip()
    if not value:
        return False
    for name in usernames:
        if value == name or value.endswith("." + name):
            return True
    for uid in user_ids:
        if value.startswith(f"{uid}."):
            return True
    return False


def read_xray_access(usernames: list[str], marzban_ids: list[int], *, limit: int = 300) -> dict[str, Any]:
    paths = _xray_log_paths()
    result: dict[str, Any] = {
        "available": bool(paths),
        "paths": [str(p) for p in paths],
        "events": [],
        "top_destinations": [],
        "error": "",
    }
    if not paths:
        result["error"] = "فایل access log در Xray پیدا نشد یا هنوز روشن نشده."
        return result
    events: list[dict[str, str]] = []
    try:
        for path in paths:
            # فقط انتهای فایل برای جلوگیری از خواندن لاگ چندصد مگی
            data = path.read_bytes()
            if len(data) > 2_000_000:
                data = data[-2_000_000:]
            text = data.decode("utf-8", "replace")
            for line in text.splitlines():
                parsed = parse_access_line(line)
                if not parsed:
                    continue
                email = parsed.get("email") or ""
                if email and not _email_matches(email, usernames, marzban_ids):
                    continue
                if not email and not any(name in line for name in usernames):
                    continue
                events.append(parsed)
        events = events[-limit:]
        counts = Counter(e["destination"] for e in events if e.get("destination"))
        result["events"] = list(reversed(events))
        result["top_destinations"] = [
            {"host": host, "count": count} for host, count in counts.most_common(30)
        ]
        return result
    except Exception as exc:
        logger.exception("خواندن access log ناموفق بود")
        result["error"] = str(exc)
        return result


def _table_exists(table: str) -> bool:
    try:
        names = connection.introspection.table_names()
        return table in names
    except Exception:
        return False


def _fetch_dicts(sql: str, params: list[Any]) -> list[dict[str, Any]]:
    try:
        with connection.cursor() as cur:
            cur.execute(sql, params)
            cols = [col[0] for col in cur.description or []]
            return [dict(zip(cols, row)) for row in cur.fetchall()]
    except Exception:
        logger.exception("کوئری لاگ ناموفق بود")
        return []


def _user_extra_fields(user_id: int) -> dict[str, Any]:
    if not _table_exists("users"):
        return {}
    rows = _fetch_dicts("SELECT * FROM users WHERE user_id = %s", [user_id])
    return rows[0] if rows else {}


def _usage_nodes(usage: dict | None) -> list[dict[str, Any]]:
    if not usage:
        return []
    rows = usage.get("usages") or usage.get("nodes") or []
    if isinstance(rows, dict):
        rows = [rows]
    out = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        out.append(
            {
                "node": row.get("node_name") or row.get("node_id") or "—",
                "used": _bytes_label(row.get("used_traffic")),
            }
        )
    return out


def _inbounds_label(value: Any) -> str:
    if not value:
        return "—"
    if isinstance(value, dict):
        parts = []
        for proto, tags in value.items():
            if isinstance(tags, (list, tuple)):
                parts.append(f"{proto}: {', '.join(str(t) for t in tags)}")
            else:
                parts.append(f"{proto}: {tags}")
        return " | ".join(parts) or "—"
    if isinstance(value, (list, tuple)):
        return ", ".join(str(v) for v in value) or "—"
    return str(value)


def collect_user_log(user: BotUser, marzban_client) -> dict[str, Any]:
    usernames = usernames_for_user(user)
    prefix = f"falcon_{int(user.user_id)}_"

    def _safe_list(loader, default=None):
        try:
            return list(loader())
        except Exception:
            logger.exception("خواندن یکی از منابع لاگ ناموفق بود")
            return default if default is not None else []

    extra = _user_extra_fields(int(user.user_id))
    orders = _safe_list(lambda: Order.objects.filter(user_id=user.user_id)[:80])
    order_ids = [o.id for o in orders]
    payments = (
        _safe_list(lambda: Payment.objects.filter(order_id__in=order_ids)[:80])
        if order_ids
        else []
    )
    invoices = (
        _safe_list(lambda: Invoice.objects.filter(order_id__in=order_ids)[:80])
        if order_ids and _table_exists("panel_invoice")
        else []
    )
    refunds = (
        _safe_list(lambda: Refund.objects.filter(order_id__in=order_ids)[:80])
        if order_ids and _table_exists("panel_refund")
        else []
    )
    messages = (
        _safe_list(lambda: OutboundMessageLog.objects.filter(user_id=user.user_id)[:50])
        if _table_exists("panel_outbound_log")
        else []
    )
    notes = (
        _safe_list(lambda: UserNote.objects.filter(user_id=user.user_id)[:30])
        if _table_exists("panel_usernote")
        else []
    )
    tags = (
        _safe_list(
            lambda: UserTag.objects.filter(user_id=user.user_id).values_list("tag", flat=True)
        )
        if _table_exists("panel_usertag")
        else []
    )
    tickets = (
        _safe_list(lambda: Ticket.objects.filter(user_id=user.user_id)[:20])
        if _table_exists("panel_ticket")
        else []
    )
    ticket_ids = [t.id for t in tickets]
    ticket_msgs = (
        _safe_list(lambda: TicketMessage.objects.filter(ticket_id__in=ticket_ids)[:80])
        if ticket_ids and _table_exists("panel_ticketmessage")
        else []
    )
    alerts = (
        _safe_list(
            lambda: AlertLog.objects.filter(user_id=user.user_id).order_by("-sent_on", "-id")[:40]
        )
        if _table_exists("panel_alertlog")
        else []
    )
    audit_targets = [str(user.user_id), *usernames]
    admin_actions = (
        _safe_list(
            lambda: AuditLog.objects.filter(target__in=audit_targets).order_by("-created_at")[:40]
        )
        if _table_exists("panel_auditlog")
        else []
    )
    invitees = _safe_list(
        lambda: BotUser.objects.filter(referred_by=user.user_id).values(
            "user_id", "username", "first_name", "created_at"
        )[:50]
    )
    wallet_rows = []
    if _table_exists("wallet_transactions"):
        wallet_rows = _fetch_dicts(
            "SELECT id, amount, kind, description, created_at FROM wallet_transactions "
            "WHERE user_id = %s ORDER BY id DESC LIMIT 80",
            [user.user_id],
        )
    referral_rows = []
    if _table_exists("referral_rewards"):
        referral_rows = _fetch_dicts(
            "SELECT id, order_id, buyer_id, referrer_id, amount, percent, created_at "
            "FROM referral_rewards WHERE buyer_id = %s OR referrer_id = %s "
            "ORDER BY id DESC LIMIT 80",
            [user.user_id, user.user_id],
        )
    gift_rows = []
    if _table_exists("panel_volume_gift"):
        gift_rows = _fetch_dicts(
            "SELECT id, campaign, gb, status, applied_usernames, created_at, claimed_at "
            "FROM panel_volume_gift WHERE user_id = %s ORDER BY id DESC LIMIT 40",
            [user.user_id],
        )

    configs = []
    for username in usernames:
        data = None
        usage = None
        try:
            data = marzban_client.get_user(username) if marzban_client else None
        except Exception:
            logger.exception("خواندن کاربر Marzban %s ناموفق بود", username)
        try:
            if marzban_client and hasattr(marzban_client, "get_user_usage"):
                usage = marzban_client.get_user_usage(username)
        except Exception:
            logger.exception("خواندن usage کاربر %s ناموفق بود", username)
        safe = _safe_user_payload(data)
        online_at = safe.get("online_at")
        configs.append(
            {
                "username": username,
                "found": bool(data),
                "status": safe.get("status") or "—",
                "used_traffic": _bytes_label(safe.get("used_traffic")),
                "lifetime_used_traffic": _bytes_label(safe.get("lifetime_used_traffic")),
                "data_limit": _bytes_label(safe.get("data_limit"))
                if safe.get("data_limit")
                else "نامحدود/نامشخص",
                "expire": _when(safe.get("expire"), sqlite_local=False),
                "created_at": _when(safe.get("created_at")),
                "online_at": _when(online_at),
                "currently_online": is_currently_online(online_at),
                "sub_updated_at": _when(safe.get("sub_updated_at")),
                "sub_revoked_at": _when(safe.get("sub_revoked_at")),
                "sub_last_user_agent": safe.get("sub_last_user_agent") or "—",
                "data_limit_reset_strategy": safe.get("data_limit_reset_strategy") or "—",
                "note": safe.get("note") or "—",
                "inbounds": _inbounds_label(safe.get("inbounds")),
                "usage_nodes": _usage_nodes(usage if isinstance(usage, dict) else None),
                "raw_keys": sorted(safe.keys()),
            }
        )

    sqlite_info = read_marzban_sqlite(usernames)
    marzban_ids = [int(i) for i in sqlite_info.get("marzban_ids") or [] if str(i).isdigit() or isinstance(i, int)]
    sqlite_users = []
    for row in sqlite_info.get("users") or []:
        public = {k: v for k, v in row.items() if k != "_id"}
        sqlite_users.append(
            {
                "username": public.get("username") or "—",
                "status": public.get("status") or "—",
                "used_traffic": _bytes_label(public.get("used_traffic")),
                "lifetime_used_traffic": _bytes_label(public.get("lifetime_used_traffic")),
                "data_limit": _bytes_label(public.get("data_limit"))
                if public.get("data_limit")
                else "نامحدود/نامشخص",
                "expire": _when(public.get("expire")),
                "created_at": _when(public.get("created_at")),
                "online_at": _when(public.get("online_at")),
                "sub_updated_at": _when(public.get("sub_updated_at")),
                "sub_revoked_at": _when(public.get("sub_revoked_at")),
                "sub_last_user_agent": public.get("sub_last_user_agent") or "—",
                "last_status_change": _when(public.get("last_status_change")),
                "edit_at": _when(public.get("edit_at")),
                "admin_id": public.get("admin_id") if public.get("admin_id") is not None else "—",
                "on_hold_timeout": _when(public.get("on_hold_timeout")),
                "auto_delete_in_days": public.get("auto_delete_in_days")
                if public.get("auto_delete_in_days") is not None
                else "—",
                "note": public.get("note") or "—",
            }
        )
        uname = row.get("username")
        current = next((c for c in configs if c["username"] == uname), None)
        if current and not current["found"]:
            current.update(
                {
                    "found": True,
                    "status": row.get("status") or current["status"],
                    "used_traffic": _bytes_label(row.get("used_traffic")),
                    "lifetime_used_traffic": _bytes_label(row.get("lifetime_used_traffic")),
                    "online_at": _when(row.get("online_at")),
                    "currently_online": is_currently_online(row.get("online_at")),
                    "sub_updated_at": _when(row.get("sub_updated_at")),
                    "sub_last_user_agent": row.get("sub_last_user_agent") or "—",
                }
            )

    sqlite_info["users"] = sqlite_users
    xray = read_xray_access(usernames, marzban_ids)
    usage_display = []
    for row in sqlite_info.get("usage_rows") or []:
        usage_display.append(
            {
                "when": _when(row.get("created_at")),
                "used": _bytes_label(row.get("used_traffic")),
                "node_id": row.get("node_id") if "node_id" in row else "—",
            }
        )

    paid_sum = sum(int(o.amount or 0) for o in orders if o.status == "paid")
    return {
        "user": user,
        "usernames": usernames,
        "username_prefix": prefix,
        "profile": {
            "user_id": user.user_id,
            "username": user.username or "—",
            "first_name": user.first_name or "—",
            "created_at": _when(user.created_at, sqlite_local=True),
            "is_admin": bool(extra.get("is_admin") or getattr(user, "is_admin", False)),
            "is_banned": user.is_banned,
            "trial_used": user.trial_used,
            "trial_credit": extra.get("trial_credit"),
            "invite_rewarded": extra.get("invite_rewarded"),
            "wallet_balance": user.wallet_balance,
            "referred_by": user.referred_by or "—",
            "referral_percent": user.referral_percent if user.referral_percent is not None else "پیش‌فرض",
            "marzban_username": user.marzban_username or "—",
            "tags": tags,
            "paid_sum": paid_sum,
            "order_count": len(orders),
        },
        "invitees": [
            {
                "user_id": row["user_id"],
                "username": row.get("username") or "—",
                "first_name": row.get("first_name") or "—",
                "created_at": _when(row.get("created_at"), sqlite_local=True),
            }
            for row in invitees
        ],
        "wallet_rows": [
            {
                "when": _when(row.get("created_at"), sqlite_local=True),
                "amount": row.get("amount"),
                "kind": row.get("kind") or "—",
                "description": row.get("description") or "—",
            }
            for row in wallet_rows
        ],
        "referral_rows": [
            {
                "when": _when(row.get("created_at"), sqlite_local=True),
                "order_id": row.get("order_id"),
                "buyer_id": row.get("buyer_id"),
                "referrer_id": row.get("referrer_id"),
                "amount": row.get("amount"),
                "percent": row.get("percent"),
                "role": "معرف" if int(row.get("referrer_id") or 0) == int(user.user_id) else "خریدار",
            }
            for row in referral_rows
        ],
        "gift_rows": [
            {
                "campaign": row.get("campaign") or "—",
                "gb": row.get("gb"),
                "status": row.get("status") or "—",
                "applied": row.get("applied_usernames") or "—",
                "created_at": _when(row.get("created_at"), sqlite_local=True),
                "claimed_at": _when(row.get("claimed_at"), sqlite_local=True),
            }
            for row in gift_rows
        ],
        "configs": configs,
        "orders": [
            {
                "id": o.id,
                "plan": o.plan_display,
                "amount": o.amount,
                "status": o.status,
                "method": o.payment_method or "—",
                "created_at": _when(o.created_at, sqlite_local=True),
                "reviewed_at": _when(o.reviewed_at, sqlite_local=True),
                "reviewed_by": o.reviewed_by or "—",
                "config_names": o.config_names_list,
                "receipt_file": o.receipt_file or "",
                "receipt_note": o.receipt_note or "",
                "admin_note": o.admin_note or "",
                "discount_code": o.discount_code or "—",
                "kind": o.kind or "",
                "quantity": o.quantity,
                "unit_price": o.unit_price,
                "extra_gb": o.extra_gb,
                "renew_username": o.renew_username or "—",
                "server_id": o.server_id or "—",
                "reseller_user_id": o.reseller_user_id or "—",
                "referral_user_id": o.referral_user_id or "—",
                "refunded": bool(o.refunded),
            }
            for o in orders
        ],
        "payments": [
            {
                "id": p.id,
                "order_id": p.order_id,
                "type": p.payment_type,
                "status": p.status,
                "reference_id": p.reference_id or "—",
                "created_at": _when(p.created_at, sqlite_local=True),
            }
            for p in payments
        ],
        "invoices": [
            {
                "order_id": inv.order_id,
                "number": inv.number,
                "created_at": _when(inv.created_at, sqlite_local=True),
            }
            for inv in invoices
        ],
        "refunds": [
            {
                "order_id": r.order_id,
                "amount": r.amount,
                "reason": r.reason or "—",
                "admin": r.admin_name or "—",
                "created_at": _when(r.created_at, sqlite_local=True),
            }
            for r in refunds
        ],
        "messages": [
            {
                "when": _when(m.created_at, sqlite_local=True),
                "kind": m.kind,
                "status": m.status,
                "actor": m.actor or "—",
                "preview": m.text_preview,
                "error": m.error,
            }
            for m in messages
        ],
        "notes": [
            {
                "when": _when(n.created_at, sqlite_local=True),
                "admin": n.admin_name,
                "body": n.body,
            }
            for n in notes
        ],
        "tickets": [
            {
                "id": t.id,
                "subject": getattr(t, "subject", ""),
                "status": getattr(t, "status", ""),
                "created_at": _when(getattr(t, "created_at", None), sqlite_local=True),
            }
            for t in tickets
        ],
        "ticket_messages": [
            {
                "ticket_id": m.ticket_id,
                "sender": m.sender,
                "admin": m.admin_name or "—",
                "when": _when(m.created_at, sqlite_local=True),
                "body": m.body,
            }
            for m in ticket_msgs
        ],
        "alerts": [
            {
                "kind": a.kind,
                "sent_on": a.sent_on,
                "cycle_key": a.cycle_key or "—",
            }
            for a in alerts
        ],
        "admin_actions": [
            {
                "when": _when(a.created_at, sqlite_local=True),
                "admin": a.admin_name,
                "action": a.display_action,
                "detail": a.detail,
                "ip": a.ip_address,
                "user_agent": a.user_agent,
                "url": a.url,
            }
            for a in admin_actions
        ],
        "sqlite": sqlite_info,
        "sqlite_users": sqlite_users,
        "usage_rows": usage_display,
        "xray": xray,
        "catalog": FIELD_CATALOG,
    }
