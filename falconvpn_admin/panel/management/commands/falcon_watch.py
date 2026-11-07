"""هشدار انقضا، حجم و سلامت سرویس‌ها. با تایمر systemd هر ده دقیقه اجرا می‌شود."""
from __future__ import annotations

import html
import os
import socket
import subprocess
from datetime import datetime, timedelta

from django.core.management.base import BaseCommand

from panel.jalali import format_jalali
from panel.models import AlertLog, BotUser
from panel.services import client_for, ensure_panel_defaults, record_health
from panel.views import _telegram_send

_STATUS_FA = {
    "active": "✅ فعال",
    "disabled": "❌ غیرفعال",
    "limited": "⚠️ حجم تمام‌شده",
    "expired": "⏰ منقضی",
    "on_hold": "⏸ معلق",
}
_FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")

# سقف دو هشدار برای هر دورهٔ اشتراک: یک بار در ۸۰٪ و یک بار در ۹۰٪.
VOLUME_TIERS = ((80, "volume_80"), (90, "volume_90"))
VOLUME_FULL_KIND = "volume_full"


def _gb(value: int | float) -> str:
    return f"{round(float(value) / (1024 ** 3), 2)}"


def _fa_num(value) -> str:
    return str(value).translate(_FA_DIGITS)


def _limit_bytes(data: dict) -> int:
    return int(data.get("data_limit") or 0)


def _used_bytes(data: dict) -> int:
    return int(data.get("used_traffic") or 0)


def volume_percent(data: dict) -> float:
    limit = _limit_bytes(data)
    if not limit:
        return 0.0
    return _used_bytes(data) * 100 / limit


def is_volume_exhausted(data: dict) -> bool:
    """حجم تمام‌شده: یا Marzban وضعیت را limited کرده یا مصرف به سقف رسیده است."""
    if str(data.get("status") or "") == "limited":
        return True
    limit = _limit_bytes(data)
    return bool(limit) and _used_bytes(data) >= limit


def volume_cycle_key(data: dict) -> str:
    """شناسهٔ دورهٔ اشتراک؛ با تمدید یا تغییر حجم، کلید عوض می‌شود و شمارش از نو آغاز می‌شود."""
    return f"{_limit_bytes(data)}:{int(data.get('expire') or 0)}"


def _user_line(data: dict) -> str:
    username = html.escape((data.get("username") or "—").strip() or "—")
    return f"👤 کانفیگ: <code>{username}</code>"


def _volume_alert_text(data: dict, threshold: int = 80) -> str:
    status = _STATUS_FA.get(str(data.get("status") or ""), data.get("status") or "نامشخص")
    limit = _limit_bytes(data)
    used = _used_bytes(data)
    remain = max(0, limit - used)
    percent = int(round(volume_percent(data)))

    expire_raw = data.get("expire")
    if expire_raw:
        expire_dt = datetime.fromtimestamp(int(expire_raw))
        expire_str = f"\u200E{format_jalali(expire_dt, 'datetime')}\u200E"
    else:
        expire_str = "—"

    return (
        "📊 <b>هشدار مصرف حجم</b>\n\n"
        f"بیش از <b>{_fa_num(threshold)}٪</b> حجم اشتراک فعال شما مصرف شده است.\n\n"
        f"{_user_line(data)}\n"
        f"🔰 وضعیت: <b>{status}</b>\n"
        f"📥 مصرف‌شده: <b>{_fa_num(_gb(used))}</b> از <b>{_fa_num(_gb(limit))}</b> گیگ "
        f"(<b>{_fa_num(percent)}٪</b>)\n"
        f"📦 باقی‌مانده: <b>{_fa_num(_gb(remain))}</b> گیگ\n"
        f"📅 انقضا: <b>{expire_str}</b>\n\n"
        "برای جلوگیری از قطع سرویس، از ربات وارد «داشبورد من» شوید و "
        "<b>تمدید اشتراک</b> را بزنید."
    )


def _volume_exhausted_text(data: dict) -> str:
    limit = _limit_bytes(data)
    used = _used_bytes(data)

    expire_raw = data.get("expire")
    if expire_raw:
        expire_dt = datetime.fromtimestamp(int(expire_raw))
        expire_str = f"\u200E{format_jalali(expire_dt, 'datetime')}\u200E"
    else:
        expire_str = "—"

    return (
        "⛔️ <b>حجم شما به اتمام رسیده است</b>\n\n"
        f"{_user_line(data)}\n"
        f"📥 مصرف‌شده: <b>{_fa_num(_gb(used))}</b> از <b>{_fa_num(_gb(limit))}</b> گیگ\n"
        f"📦 باقی‌مانده: <b>{_fa_num(0)}</b> گیگ\n"
        f"📅 انقضا: <b>{expire_str}</b>\n\n"
        "برای ادامهٔ سرویس، از ربات وارد «داشبورد من» شوید و "
        "<b>تمدید اشتراک</b> را بزنید."
    )


def _send_once(user_id: int, kind: str, cycle_key: str, text: str) -> bool:
    """یک بار برای هر (کاربر، نوع، دوره) پیام می‌فرستد و همان بار را ثبت می‌کند."""
    if AlertLog.objects.filter(
        user_id=user_id, kind=kind, cycle_key=cycle_key
    ).exists():
        return False
    if not _telegram_send(user_id, text):
        return False
    AlertLog.objects.get_or_create(
        user_id=user_id,
        kind=kind,
        cycle_key=cycle_key,
        defaults={"sent_on": datetime.now().strftime("%Y-%m-%d")},
    )
    return True


def send_volume_alerts(user_id: int, data: dict) -> list[str]:
    """منطق هشدار حجم. لیست نوع پیام‌های ارسال‌شده در این اجرا را برمی‌گرداند."""
    if not _limit_bytes(data):
        return []
    cycle = volume_cycle_key(data)
    if is_volume_exhausted(data):
        if _send_once(user_id, VOLUME_FULL_KIND, cycle, _volume_exhausted_text(data)):
            return [VOLUME_FULL_KIND]
        return []
    percent = volume_percent(data)
    for threshold, kind in VOLUME_TIERS:
        if percent < threshold:
            break
        # در هر اجرا حداکثر یک پیام حجم می‌رود؛ هشدار بعدی به اجرای بعد می‌ماند
        if _send_once(user_id, kind, cycle, _volume_alert_text(data, threshold)):
            return [kind]
    return []


class Command(BaseCommand):
    help = "هشدار انقضا، حجم و سلامت Falcon"

    def handle(self, *args, **options):
        ensure_panel_defaults()
        self._health()
        self._usage()
        self.stdout.write("falcon_watch done")

    def _once(self, user_id: int, kind: str, text: str) -> None:
        today = datetime.now().strftime("%Y-%m-%d")
        _send_once(user_id, kind, f"day:{today}", text)

    def _admins(self) -> list[int]:
        raw = os.getenv("ALERT_ADMIN_IDS", "")
        return [int(part) for part in raw.split(",") if part.strip().isdigit()]

    def _health(self) -> None:
        try:
            bot = subprocess.run(
                ["systemctl", "is-active", "falcon-bot"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            bot_ok = bot.stdout.strip() == "active"
            bot_detail = bot.stdout.strip() or "unknown"
        except (OSError, subprocess.TimeoutExpired):
            bot_ok, bot_detail = False, "systemctl failed"
        record_health("bot", bot_ok, bot_detail)

        xray_ok = False
        try:
            with socket.create_connection(("127.0.0.1", 443), 3):
                xray_ok = True
        except OSError:
            xray_ok = False
        record_health("xray", xray_ok, "443")

        client = client_for()
        marzban_ok = bool(client.configured and client.login())
        record_health("marzban", marzban_ok, "login")

        if bot_ok and xray_ok and marzban_ok:
            return
        text = f"⚠️ Falcon\nربات: {bot_detail}\nپورت ۴۴۳: {'بالا' if xray_ok else 'پایین'}\nMarzban: {'بالا' if marzban_ok else 'پایین'}"
        for admin_id in self._admins():
            self._once(admin_id, "health", text)

    def _usage(self) -> None:
        client = client_for()
        today = datetime.now().date()
        soon = today + timedelta(days=3)
        users = BotUser.objects.exclude(marzban_username__isnull=True).exclude(marzban_username="")
        for user in users.iterator():
            data = client.get_user(user.marzban_username or "")
            if not data:
                continue
            expire = data.get("expire")
            if expire:
                exp = datetime.fromtimestamp(int(expire)).date()
                if today <= exp <= soon:
                    self._once(
                        int(user.user_id),
                        "expire",
                        f"⏳ اشتراک شما تا {exp.isoformat()} تمام می‌شود. برای تمدید از ربات خرید کنید.",
                    )
            send_volume_alerts(int(user.user_id), data)
