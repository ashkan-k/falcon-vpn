"""هندلر داشبورد کاربر"""
from __future__ import annotations

import html

from telegram import Update
from telegram.ext import ContextTypes

from utils.helpers import bytes_to_gb, extract_direct_link, to_shamsi
from utils.helpers import user_menu_keyboard
from utils.keyboard import dashboard_keyboard

STATUS_MAP = {
    "active": "✅ فعال",
    "disabled": "❌ غیرفعال",
    "limited": "⚠️ حجم تمام شده",
    "expired": "⏰ منقضی شده",
    "on_hold": "⏸ معلق",
}


def _format_config(index: int, total: int, user: dict) -> str:
    username = user.get("username") or "—"
    status = STATUS_MAP.get(user.get("status", ""), user.get("status") or "نامشخص")
    used = int(user.get("used_traffic") or 0)
    limit = int(user.get("data_limit") or 0)
    used_gb = bytes_to_gb(used)
    if limit > 0:
        limit_gb = bytes_to_gb(limit)
        remain_gb = max(0, round(limit_gb - used_gb, 2))
        traffic = f"📥 {used_gb} از {limit_gb} گیگ · باقی‌مانده {remain_gb} گیگ"
    else:
        traffic = f"📥 مصرف: {used_gb} گیگ · نامحدود"

    expire = user.get("expire")
    expire_str = to_shamsi(expire) if expire else "—"
    online = "🟢 آنلاین" if user.get("online_at") else "⚪ آفلاین"

    lines = [
        f"<b>کانفیگ {index}/{total}</b>",
        f"👤 <code>{username}</code>",
        f"🔰 وضعیت: <b>{status}</b> · {online}",
        traffic,
        f"📅 انقضا: <b>{expire_str}</b>",
    ]
    link = extract_direct_link(user)
    if link:
        lines.append(f"🔗 لینک:\n<code>{html.escape(link, quote=False)}</code>")
    return "\n".join(lines)


async def show_dashboard(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """نمایش همه کانفیگ‌های فعال کاربر با حجم و انقضا."""
    user_id = update.effective_user.id
    db = context.bot_data["db"]
    marzban = context.bot_data["marzban"]

    configs = await marzban.users_for_telegram(user_id)

    # اگر جستجو چیزی نداد، همان یوزرنیم ذخیره‌شده در ربات را هم چک کن
    if not configs:
        bot_user = await db.get_user(user_id)
        stored = (bot_user or {}).get("marzban_username")
        if stored:
            one = await marzban.get_user(stored)
            if one:
                configs = [one]

    if not configs:
        text = (
            "📊 <b>داشبورد من</b>\n\n"
            "❌ شما هنوز اشتراک فعالی ندارید.\n\n"
            "برای خرید اشتراک از منوی پایین اقدام کنید."
        )
        markup = await user_menu_keyboard(db, user_id)
        await update.message.reply_text(text, reply_markup=markup, parse_mode="HTML")
        return

    # آخرین کانفیگ را در جدول ربات هم به‌روز نگه دار
    latest = configs[0].get("username")
    if latest:
        await db.set_marzban_username(user_id, latest)

    total = len(configs)
    header = f"📊 <b>داشبورد من</b>\nتعداد کانفیگ: <b>{total}</b>\n"
    blocks = [_format_config(i, total, cfg) for i, cfg in enumerate(configs, start=1)]
    text = header + "\n\n──────────────\n\n".join(blocks)

    # محدودیت طول پیام تلگرام
    if len(text) > 3900:
        short_blocks = []
        for i, cfg in enumerate(configs, start=1):
            username = cfg.get("username") or "—"
            status = STATUS_MAP.get(cfg.get("status", ""), cfg.get("status") or "—")
            used = bytes_to_gb(int(cfg.get("used_traffic") or 0))
            limit = int(cfg.get("data_limit") or 0)
            limit_txt = f"{bytes_to_gb(limit)} گیگ" if limit else "نامحدود"
            expire = to_shamsi(cfg.get("expire")) if cfg.get("expire") else "—"
            short_blocks.append(
                f"{i}) <code>{username}</code>\n"
                f"   {status} · {used}/{limit_txt} · تا {expire}"
            )
        text = header + "\n".join(short_blocks)

    await update.message.reply_text(
        text,
        reply_markup=dashboard_keyboard(),
        parse_mode="HTML",
        disable_web_page_preview=True,
    )
