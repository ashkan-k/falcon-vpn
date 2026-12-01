"""مسیریابی دکمه‌های شیشه‌ای پرداخت."""
from __future__ import annotations

from telegram import Update
from telegram.ext import ContextTypes


async def payment_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    from handlers import shop

    query = update.callback_query
    data = (query.data or "").strip()
    await query.answer()
    if data == "pay:card":
        await shop.pay_card(update, context)
    elif data == "pay:online":
        await shop.pay_online(update, context)
    elif data == "pay:wallet":
        await shop.pay_wallet(update, context)
    elif data == "pay:cancel":
        await shop.cancel_order(update, context)
    else:
        await query.message.reply_text("این روش پرداخت در دسترس نیست.")
