"""هندلر شروع و ثبت‌نام"""
from __future__ import annotations

import re

from telegram import Update
from telegram.ext import ContextTypes

from handlers.channel import is_channel_member, prompt_join
from utils.keyboard import main_menu_keyboard

DEFAULT_WELCOME = (
    "🦅 <b>به Falcon VPN خوش آمدید!</b>\n\n"
    "سلام {name} عزیز 👋\n\n"
    "با ما اینترنت آزاد، سریع و امن رو تجربه کنید.\n\n"
    "🎁 <b>هدیه خوش‌آمدگویی:</b> یک‌بار می‌توانید "
    "<b>۵۰۰ مگابایت تست رایگان</b> بگیرید و کیفیت سرویس را امتحان کنید "
    "— از دکمه «تست رایگان ۵۰۰ مگ» در منو استفاده کنید.\n\n"
    "از منوی پایین گزینه مورد نظرتون رو انتخاب کنید:"
)


def _parse_referrer(args: list[str] | None) -> int | None:
    if not args:
        return None
    raw = (args[0] or "").strip()
    m = re.fullmatch(r"(?:ref[_-]?)?(\d{5,15})", raw, flags=re.I)
    if not m:
        return None
    return int(m.group(1))


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    db = context.bot_data["db"]

    await db.create_user(user.id, user.username, user.first_name)

    referrer_id = _parse_referrer(context.args)
    referral_note = ""
    if referrer_id:
        ok = await db.set_referred_by(user.id, referrer_id)
        if ok:
            referral_note = "\n\n🎁 با کد دعوت وارد شدید؛ بعد از اولین خرید، پاداش به دعوت‌کننده واریز می‌شود."

    context.user_data.clear()

    settings = await db.get_settings(
        ["maintenance_mode", "maintenance_message", "welcome_message"]
    )
    trial_used = await db.has_used_trial(user.id)
    menu = main_menu_keyboard(user.id, show_trial=not trial_used)

    if str(settings.get("maintenance_mode", "0")).strip() in {"1", "true", "yes", "on"}:
        msg = settings.get("maintenance_message") or "🛠 ربات موقتاً در دسترس نیست."
        await update.message.reply_text(
            msg,
            reply_markup=menu,
            parse_mode="HTML",
        )
        return

    if not await is_channel_member(context, user.id):
        await prompt_join(update, context)
        return

    template = (settings.get("welcome_message") or "").strip() or DEFAULT_WELCOME
    try:
        text = template.format(name=user.first_name or "کاربر")
    except (KeyError, ValueError, IndexError):
        text = template.replace("{name}", user.first_name or "کاربر")
    text = text + referral_note
    if not trial_used and "تست رایگان" not in text:
        text += (
            "\n\n🎁 <b>هدیه خوش‌آمدگویی:</b> یک‌بار "
            "<b>۵۰۰ مگابایت تست رایگان</b> از دکمه منو بگیرید."
        )

    await update.message.reply_text(
        text,
        reply_markup=menu,
        parse_mode="HTML",
    )
