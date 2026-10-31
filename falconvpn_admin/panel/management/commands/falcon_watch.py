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


def _gb(value: int | float) -> str:
    return f"{round(float(value) / (1024 ** 3), 2)}"


def _fa_num(value) -> str:
    return str(value).translate(_FA_DIGITS)


def _volume_alert_text(data: dict) -> str:
    username = (data.get("username") or "—").strip() or "—"
    status = _STATUS_FA.get(str(data.get("status") or ""), data.get("status") or "نامشخص")
    limit = int(data.get("data_limit") or 0)
    used = int(data.get("used_traffic") or 0)
    remain = max(0, limit - used)
    percent = int((used * 100) / limit) if limit else 0
    used_gb = _gb(used)
    limit_gb = _gb(limit)
    remain_gb = _gb(remain)

    expire_raw = data.get("expire")
    if expire_raw:
        expire_dt = datetime.fromtimestamp(int(expire_raw))
        expire_str = f"\u200E{format_jalali(expire_dt, 'datetime')}\u200E"
    else:
        expire_str = "—"

    return (
        "📊 <b>هشدار مصرف حجم</b>\n\n"
        "بیش از <b>۸۰٪</b> حجم اشتراک فعال شما مصرف شده است.\n\n"
        f"👤 کانفیگ: <code>{html.escape(username)}</code>\n"
        f"🔰 وضعیت: <b>{status}</b>\n"
        f"📥 مصرف‌شده: <b>{_fa_num(used_gb)}</b> از <b>{_fa_num(limit_gb)}</b> گیگ "
        f"(<b>{_fa_num(percent)}٪</b>)\n"
        f"📦 باقی‌مانده: <b>{_fa_num(remain_gb)}</b> گیگ\n"
        f"📅 انقضا: <b>{expire_str}</b>\n\n"
        "برای جلوگیری از قطع سرویس، از ربات وارد «داشبورد من» شوید و "
        "<b>تمدید اشتراک</b> را بزنید."
    )


class Command(BaseCommand):
    help = "هشدار انقضا، حجم و سلامت Falcon"

    def handle(self, *args, **options):
        ensure_panel_defaults()
        self._health()
        self._usage()
        self.stdout.write("falcon_watch done")

    def _once(self, user_id: int, kind: str, text: str) -> None:
        today = datetime.now().strftime("%Y-%m-%d")
        if AlertLog.objects.filter(user_id=user_id, kind=kind, sent_on=today).exists():
            return
        if _telegram_send(user_id, text):
            AlertLog.objects.get_or_create(user_id=user_id, kind=kind, sent_on=today)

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
            limit = int(data.get("data_limit") or 0)
            used = int(data.get("used_traffic") or 0)
            if limit and used / limit >= 0.8:
                self._once(
                    int(user.user_id),
                    "volume",
                    _volume_alert_text(data),
                )
