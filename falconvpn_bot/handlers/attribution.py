"""ثبت منبع ورود کاربر از دیپ‌لینک /start (برای گزارش مارکتینگ پنل)."""
from __future__ import annotations

import logging

from telegram import Update
from telegram.ext import ContextTypes

from utils.attribution import classify_start_payload, extract_start_payload

logger = logging.getLogger(__name__)


async def capture_start_source(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """گروه -2: قبل از قفل تعمیر و قبل از ثبت‌نام اجرا می‌شود و هیچ‌وقت جریان /start را قطع نمی‌کند."""
    try:
        message = update.message
        user = update.effective_user
        chat = update.effective_chat
        if message is None or user is None or chat is None or chat.type != "private":
            return
        payload = extract_start_payload(message.text)
        if payload is None:
            return
        db = context.bot_data.get("db")
        if db is None:
            return
        source = classify_start_payload(payload, user.id)
        is_new = await db.record_start_source(user.id, source)
        if is_new or source["payload"]:
            logger.info(
                "منبع ورود user=%s new=%s kind=%s code=%s",
                user.id,
                is_new,
                source["kind"],
                source["code"],
            )
    except Exception:
        logger.exception("ثبت منبع ورود ناموفق بود")
