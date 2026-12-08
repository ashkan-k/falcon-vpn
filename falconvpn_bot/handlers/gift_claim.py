"""دریافت هدیه حجم از دیپ‌لینک شخصی."""
from __future__ import annotations

import logging

from telegram import Update
from telegram.ext import ContextTypes

from config import to_fa_digits
from utils.helpers import user_menu_keyboard

logger = logging.getLogger(__name__)


async def try_handle_volume_gift(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """اگر /start با gift5_<token> باشد، هدیه را اعمال می‌کند. True = هندل شد."""
    args = context.args or []
    if not args:
        return False
    raw = (args[0] or "").strip()
    if not raw.lower().startswith("gift5_"):
        return False
    token = raw[6:].strip()
    if not token:
        return False

    user = update.effective_user
    db = context.bot_data["db"]
    marzban = context.bot_data.get("marzban")
    menu = await user_menu_keyboard(db, user.id)

    gift = await db.get_volume_gift_by_token(token)
    if not gift:
        await update.message.reply_text(
            "این لینک هدیه معتبر نیست یا منقضی شده است.",
            reply_markup=menu,
        )
        return True

    if int(gift["user_id"]) != int(user.id):
        await update.message.reply_text(
            "این لینک هدیه مخصوص حساب دیگری است. با همان اکانت تلگرامی که پیام را گرفتید وارد شوید.",
            reply_markup=menu,
        )
        return True

    if (gift.get("status") or "") == "claimed":
        await update.message.reply_text(
            "✅ این هدیه قبلاً برای شما فعال شده است.",
            reply_markup=menu,
        )
        return True

    gb = int(gift.get("gb") or 5)
    if not marzban:
        await update.message.reply_text(
            "فعلاً امکان فعال‌سازی هدیه نیست. کمی بعد دوباره روی لینک بزنید.",
            reply_markup=menu,
        )
        return True

    applied: list[str] = []
    try:
        configs = await marzban.users_for_telegram(user.id)
        for cfg in configs:
            username = str(cfg.get("username") or "").strip()
            if not username:
                continue
            limit = int(cfg.get("data_limit") or 0)
            if limit <= 0:
                # نامحدود: فقط چند روز اضافه کن تا هدیه بی‌اثر نباشد
                result = await marzban.extend_user(username, add_gb=0, add_days=3)
            else:
                result = await marzban.extend_user(username, add_gb=gb)
            if result:
                applied.append(username)

        if not applied:
            # مشتری کانفیگ فعالی ندارد — یک سرویس هدیه ۵ گیگ بساز
            username, result = await marzban.create_fresh_user(
                user.id, gb, 30, name="apology"
            )
            if username and result:
                applied.append(username)
                await db.set_marzban_username(user.id, username)
    except Exception:
        logger.exception("اعمال هدیه حجم برای user=%s ناموفق بود", user.id)
        await update.message.reply_text(
            "⚠️ فعال‌سازی هدیه با خطا روبه‌رو شد. لطفاً چند دقیقه دیگر دوباره تلاش کنید یا به پشتیبانی پیام دهید.",
            reply_markup=menu,
        )
        return True

    if not applied:
        await update.message.reply_text(
            "⚠️ متأسفانه فعال‌سازی هدیه انجام نشد. با پشتیبانی در ارتباط باشید.",
            reply_markup=menu,
        )
        return True

    await db.mark_volume_gift_claimed(int(gift["id"]), applied)
    names = "\n".join(f"• <code>{u}</code>" for u in applied)
    await update.message.reply_text(
        (
            f"🎁 <b>هدیه شما فعال شد!</b>\n\n"
            f"➕ <b>{to_fa_digits(gb)} گیگابایت</b> به سرویس‌های زیر اضافه شد "
            f"(اگر سرویس نامحدود بود، ۳ روز تمدید شد):\n"
            f"{names}\n\n"
            "از بخش «سرویس‌های من» می‌توانید وضعیت را ببینید.\n"
            "ممنون از صبوری‌تان ❤️"
        ),
        parse_mode="HTML",
        reply_markup=menu,
    )
    return True
