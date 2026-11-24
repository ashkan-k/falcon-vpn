"""عضویت اجباری در کانال قبل از استفاده از ربات."""
from __future__ import annotations

import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

from config import ADMIN_IDS, CHANNEL_URL, CHANNEL_USERNAME
from utils.keyboard import main_menu_keyboard

logger = logging.getLogger(__name__)

CB_CHECK_JOIN = "channel:check"


def join_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("📢 عضویت در کانال", url=CHANNEL_URL)],
            [InlineKeyboardButton("✅ عضو شدم", callback_data=CB_CHECK_JOIN)],
        ]
    )


JOIN_TEXT = (
    "برای استفاده از ربات، اول در کانال Falcon VPN عضو شوید.\n\n"
    f"کانال: {CHANNEL_URL}\n\n"
    "بعد از عضویت، دکمه «عضو شدم» را بزنید."
)


async def is_channel_member(context: ContextTypes.DEFAULT_TYPE, user_id: int) -> bool:
    if user_id in ADMIN_IDS:
        return True
    if not CHANNEL_USERNAME:
        return True
    try:
        member = await context.bot.get_chat_member(
            chat_id=f"@{CHANNEL_USERNAME}",
            user_id=user_id,
        )
    except Exception as exc:
        logger.warning("چک عضویت کانال ناموفق user=%s: %s", user_id, exc)
        # اگر ربات ادمین کانال نباشد، کاربر را قفل نکن
        return True

    status = getattr(member, "status", "") or ""
    if status in {"creator", "administrator", "member"}:
        return True
    if status == "restricted":
        return bool(getattr(member, "is_member", False))
    return False


async def require_channel(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> bool:
    """اگر عضو نباشد پیام قفل می‌فرستد و False برمی‌گرداند."""
    user = update.effective_user
    if not user:
        return False
    if await is_channel_member(context, user.id):
        return True

    target = update.effective_message or (
        update.callback_query.message if update.callback_query else None
    )
    if target:
        await target.reply_text(JOIN_TEXT, reply_markup=join_keyboard())
    return False


async def prompt_join(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(JOIN_TEXT, reply_markup=join_keyboard())


async def check_joined_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    user = update.effective_user
    if not user:
        await query.answer()
        return

    if not await is_channel_member(context, user.id):
        await query.answer("هنوز عضو کانال نیستید.", show_alert=True)
        try:
            await query.edit_message_text(JOIN_TEXT, reply_markup=join_keyboard())
        except Exception:
            await query.message.reply_text(JOIN_TEXT, reply_markup=join_keyboard())
        return

    await query.answer("✅ عضویت تأیید شد")
    text = (
        "✅ عضویت تأیید شد.\n\n"
        "حالا می‌توانید از منوی پایین ربات استفاده کنید."
    )
    try:
        await query.edit_message_text(text)
    except Exception:
        await query.message.reply_text(text)
    db = context.bot_data["db"]
    show_trial = not await db.has_used_trial(user.id)
    await query.message.reply_text(
        "از منوی زیر گزینه مورد نظرتان را انتخاب کنید:"
        + ("\n🎁 می‌توانید یک‌بار تست رایگان ۵۰۰ مگ بگیرید." if show_trial else ""),
        reply_markup=main_menu_keyboard(user.id, show_trial=show_trial),
    )
