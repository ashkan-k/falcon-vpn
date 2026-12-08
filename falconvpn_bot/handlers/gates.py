"""قفل سراسری حالت تعمیر و فروش."""
from __future__ import annotations

import logging

from telegram import Update
from telegram.ext import ApplicationHandlerStop, ContextTypes

from config import is_admin

logger = logging.getLogger(__name__)

SHOP_DISABLED_MSG = (
    "🔒 فروش فعلاً غیرفعال است.\n\n"
    "خرید سرویس، تمدید، افزایش حجم، تست رایگان و شارژ کیف پول موقتاً در دسترس نیست.\n"
    "سرویس‌های فعلی، داشبورد و پشتیبانی همچنان کار می‌کنند."
)

DEFAULT_MAINTENANCE_MSG = (
    "🛠 ربات موقتاً در حال به‌روزرسانی است. لطفاً کمی بعد دوباره تلاش کنید."
)

# در حالت تعمیر فقط این عملیات ادمین (تأیید/رد سفارش) باید بماند
_ADMIN_OPS_CALLBACK_PREFIXES = ("approve:", "reject:", "ban:", "unban:")


async def _settings(context: ContextTypes.DEFAULT_TYPE, keys: list[str]) -> dict[str, str]:
    db = context.bot_data.get("db")
    if not db:
        return {}
    return await db.get_settings(keys)


def _flag(settings: dict[str, str], key: str, default: bool = False) -> bool:
    val = settings.get(key)
    if val is None or val == "":
        return default
    return str(val).strip().lower() in {"1", "true", "yes", "on"}


def _admin_ops_allowed(update: Update) -> bool:
    """تأیید/رد سفارش ادمین حتی در تعمیر باید کار کند."""
    user = update.effective_user
    if not user or not is_admin(user.id):
        return False
    data = ""
    if update.callback_query:
        data = (update.callback_query.data or "").strip()
    return any(data.startswith(p) for p in _ADMIN_OPS_CALLBACK_PREFIXES)


async def reply_gate_message(update: Update, text: str) -> None:
    """پاسخ مطمئن به کاربر؛ بدون وابستگی به parse_mode HTML."""
    plain = (text or "").strip() or DEFAULT_MAINTENANCE_MSG
    chat = update.effective_chat
    chat_id = chat.id if chat else None

    if update.callback_query:
        try:
            await update.callback_query.answer(plain[:180], show_alert=True)
        except Exception:
            try:
                await update.callback_query.answer()
            except Exception:
                pass

    if chat_id is not None:
        try:
            await update.get_bot().send_message(chat_id=chat_id, text=plain)
            return
        except Exception:
            logger.exception("ارسال پیام قفل به chat_id=%s ناموفق", chat_id)

    msg = update.effective_message
    if msg is not None:
        try:
            await msg.reply_text(plain)
        except Exception:
            logger.exception("reply_text قفل ناموفق بود")


async def maintenance_gate(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """گروه -1: حالت تعمیر همه را قفل می‌کند (حتی ادمین)، جز تأیید/رد سفارش."""
    if _admin_ops_allowed(update):
        return

    # آپدیت‌های بدون کاربر (مثلاً وضعیت کانال) را بی‌سروصدا رد نکن؛ فقط رد شو
    if not update.effective_user and not update.effective_chat:
        return

    try:
        settings = await _settings(context, ["maintenance_mode", "maintenance_message"])
    except Exception:
        logger.exception("خواندن تنظیمات تعمیر ناموفق")
        return

    if not _flag(settings, "maintenance_mode", False):
        return

    text = (settings.get("maintenance_message") or "").strip() or DEFAULT_MAINTENANCE_MSG
    await reply_gate_message(update, text)
    raise ApplicationHandlerStop


async def ensure_shop_enabled(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """اگر فروش خاموش باشد پیام می‌دهد و False برمی‌گرداند (برای همه، حتی ادمین)."""
    try:
        settings = await _settings(context, ["shop_enabled"])
    except Exception:
        logger.exception("خواندن تنظیمات فروش ناموفق")
        return True

    # پیش‌فرض روشن است تا با رفتار قبلی سازگار بماند
    if _flag(settings, "shop_enabled", True):
        return True

    await reply_gate_message(update, SHOP_DISABLED_MSG)
    return False
