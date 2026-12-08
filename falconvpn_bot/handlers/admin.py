"""هندلر پنل ادمین"""
from __future__ import annotations

import asyncio
import logging

from telegram import Update
from telegram.ext import ContextTypes

from config import format_price, is_admin
from utils.helpers import rtl, user_menu_keyboard
from utils.keyboard import (
    admin_keyboard,
    admin_order_keyboard,
    admin_user_keyboard,
)

logger = logging.getLogger(__name__)


async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """نمایش پنل ادمین"""
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await update.message.reply_text("⛔ دسترسی ندارید.")
        return

    context.user_data["admin_mode"] = True
    await update.message.reply_text(
        "🛠 <b>پنل مدیریت</b>\n\nیکی از گزینه‌ها رو از منوی پایین انتخاب کنید:",
        reply_markup=admin_keyboard(),
        parse_mode="HTML",
    )


async def admin_stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """آمار کلی"""
    db = context.bot_data["db"]
    total = await db.count_users()
    active = await db.count_active_users()
    revenue = await db.total_revenue()
    today = await db.today_users_count()

    text = (
        f"📊 <b>آمار سیستم</b>\n\n"
        f"👥 کل کاربران: <b>{total}</b>\n"
        f"✅ کاربران فعال: <b>{active}</b>\n"
        f"💰 درآمد کل: <b>{format_price(revenue)} تومان</b>\n"
        f"📅 کاربران امروز: <b>{today}</b>"
    )
    await update.message.reply_text(
        text, reply_markup=admin_keyboard(), parse_mode="HTML"
    )


async def admin_users(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """جستجوی کاربر"""
    context.user_data["admin_search"] = True
    await update.message.reply_text(
        "👥 <b>جستجوی کاربر</b>\n\n"
        "نام کاربری، نام یا آیدی عددی کاربر رو بفرستید:",
        parse_mode="HTML",
        reply_markup=admin_keyboard(),
    )


async def handle_user_search(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """جستجوی کاربر توسط ادمین"""
    if not context.user_data.get("admin_search"):
        return
    context.user_data["admin_search"] = False

    db = context.bot_data["db"]
    query_text = update.message.text.strip()
    results = await db.search_users(query_text)

    if not results:
        await update.message.reply_text(
            "❌ کاربری پیدا نشد.", reply_markup=admin_keyboard()
        )
        return

    for u in results[:5]:
        text = (
            f"👤 <b>کاربر</b>\n"
            f"🆔 آیدی: <code>{u['user_id']}</code>\n"
            f"📛 نام: {u.get('first_name') or '—'}\n"
            f"🏷 یوزرنیم: @{u.get('username') or '—'}\n"
            f"🔰 Marzban: <code>{u.get('marzban_username') or '—'}</code>\n"
            f"🚫 وضعیت: {'مسدود' if u.get('is_banned') else 'فعال'}"
        )
        await update.message.reply_text(
            text,
            reply_markup=admin_user_keyboard(u["user_id"], bool(u.get("is_banned"))),
            parse_mode="HTML",
        )


async def admin_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """شروع ارسال همگانی"""
    context.user_data["broadcast"] = True
    await update.message.reply_text(
        "📨 <b>ارسال همگانی</b>\n\nمتن پیام رو بفرستید:",
        parse_mode="HTML",
        reply_markup=admin_keyboard(),
    )


async def _log_outbound_batch(
    db,
    *,
    actor: str,
    audience: str,
    text: str,
    results: list[tuple[int, bool, str]],
) -> int | None:
    """ثبت batch + هر delivery در جداول پنل (اگر وجود داشته باشند)."""
    try:
        await db._execute(
            """
            CREATE TABLE IF NOT EXISTS panel_outbound_batch (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kind VARCHAR(32) NOT NULL,
                audience VARCHAR(64) NOT NULL DEFAULT '',
                actor VARCHAR(64) NOT NULL DEFAULT '',
                text TEXT NOT NULL DEFAULT '',
                total INTEGER NOT NULL DEFAULT 0,
                sent INTEGER NOT NULL DEFAULT 0,
                failed INTEGER NOT NULL DEFAULT 0,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        await db._execute(
            """
            CREATE TABLE IF NOT EXISTS panel_outbound_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                batch_id INTEGER NULL,
                user_id BIGINT NOT NULL,
                kind VARCHAR(32) NOT NULL DEFAULT 'direct',
                actor VARCHAR(64) NOT NULL DEFAULT '',
                status VARCHAR(16) NOT NULL DEFAULT 'ok',
                error VARCHAR(512) NOT NULL DEFAULT '',
                text_preview VARCHAR(240) NOT NULL DEFAULT '',
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        sent = sum(1 for _, ok, _ in results if ok)
        failed = len(results) - sent
        preview = (text or "").replace("\n", " ").strip()
        batch_id = await db._execute(
            """
            INSERT INTO panel_outbound_batch
                (kind, audience, actor, text, total, sent, failed, created_at)
            VALUES ('broadcast', ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """,
            (audience, actor, text or "", len(results), sent, failed),
        )
        batch_id = int(batch_id or 0) or None
        for uid, ok, err in results:
            await db._execute(
                """
                INSERT INTO panel_outbound_log
                    (batch_id, user_id, kind, actor, status, error, text_preview, created_at)
                VALUES (?, ?, 'broadcast', ?, ?, ?, ?, CURRENT_TIMESTAMP)
                """,
                (
                    batch_id,
                    int(uid),
                    actor,
                    "ok" if ok else "fail",
                    (err or "")[:512],
                    preview[:220],
                ),
            )
        return batch_id
    except Exception:
        logger.exception("ثبت لاگ ارسال همگانی ربات ناموفق بود")
        return None


async def handle_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """ارسال پیام به همه کاربران"""
    if not context.user_data.get("broadcast"):
        return
    context.user_data["broadcast"] = False

    db = context.bot_data["db"]
    text = update.message.text
    actor = str(update.effective_user.id)
    user_ids = await db.get_all_user_ids()

    sent, failed = 0, 0
    results: list[tuple[int, bool, str]] = []
    for uid in user_ids:
        try:
            await context.bot.send_message(chat_id=uid, text=text)
            sent += 1
            results.append((int(uid), True, ""))
            await asyncio.sleep(0.05)
        except Exception as exc:
            failed += 1
            results.append((int(uid), False, f"{type(exc).__name__}: {exc}"[:500]))

    batch_id = await _log_outbound_batch(
        db,
        actor=actor,
        audience="all",
        text=text or "",
        results=results,
    )
    extra = f"\n🧾 گزارش: batch #{batch_id}" if batch_id else ""
    await update.message.reply_text(
        f"✅ ارسال شد: {sent}\n❌ ناموفق: {failed}{extra}",
        reply_markup=admin_keyboard(),
    )


async def admin_pending(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """نمایش سفارشات در انتظار تایید"""
    db = context.bot_data["db"]
    orders = await db.get_pending_orders()

    if not orders:
        await update.message.reply_text(
            "✅ سفارش معلقی وجود ندارد.",
            reply_markup=admin_keyboard(),
        )
        return

    await update.message.reply_text(
        "⏳ سفارشات در انتظار تایید:",
        reply_markup=admin_keyboard(),
    )
    for order in orders[:10]:
        plan = await db.get_plan(order["plan_name"]) or {}
        text = rtl(
            f"🧾 <b>سفارش #{order['id']}</b>\n"
            f"👤 کاربر: <code>{order['user_id']}</code>\n"
            f"📦 پلن: {plan.get('name', order['plan_name'])}\n"
            f"💰 مبلغ: {format_price(order['amount'])} تومان\n"
            f"📅 تاریخ: {order['created_at']}\n"
            f"📌 وضعیت: {order['status']}"
        )
        await update.message.reply_text(
            text,
            reply_markup=admin_order_keyboard(order["id"], order["user_id"]),
            parse_mode="HTML",
        )


REVIEWABLE_STATUSES = {"pending", "awaiting_review"}

STATUS_FA = {
    "pending": "در انتظار پرداخت",
    "awaiting_review": "در انتظار بررسی رسید",
    "paid": "تاییدشده / پرداخت‌شده",
    "failed": "ردشده",
    "cancelled": "لغوشده",
    "processing": "در حال بررسی",
}


def _admin_name(update: Update) -> str:
    user = update.effective_user
    if getattr(user, "username", None):
        return f"@{user.username}"
    return getattr(user, "full_name", None) or str(getattr(user, "id", "ادمین"))


def _is_reviewable(order: dict) -> bool:
    return str(order.get("status") or "").strip().lower() in REVIEWABLE_STATUSES


async def _notify_other_admins(
    context: ContextTypes.DEFAULT_TYPE,
    *,
    actor_id: int,
    order: dict,
    action_fa: str,
    actor_name: str,
) -> None:
    """به بقیه ادمین‌ها اطلاع می‌دهد که سفارش توسط ادمین دیگری بررسی شد."""
    from config import NOTIFY_IDS

    order_id = int(order.get("id") or 0)
    text = rtl(
        f"🔔 <b>سفارش #{order_id} {action_fa}</b>\n\n"
        f"👤 ادمین: <b>{actor_name}</b>\n"
        f"👥 کاربر: <code>{order.get('user_id')}</code>\n"
        f"📌 وضعیت جدید: <b>{STATUS_FA.get(str(order.get('status') or '').lower(), order.get('status'))}</b>\n\n"
        "این سفارش از صف بررسی خارج شد؛ نیازی به اقدام دوباره نیست."
    )
    for admin_id in NOTIFY_IDS:
        if int(admin_id) == int(actor_id):
            continue
        try:
            await context.bot.send_message(
                chat_id=int(admin_id), text=text, parse_mode="HTML"
            )
        except Exception as exc:
            logger.warning("اطلاع‌رسانی به ادمین %s ناموفق: %s", admin_id, exc)


async def _answer_already_handled(
    update: Update, context: ContextTypes.DEFAULT_TYPE, order: dict, order_id: int
) -> None:
    """سفارشی که قبلاً بررسی شده را دوباره قابل اقدام نمی‌کند."""
    query = update.callback_query
    reviewer = order.get("reviewed_by")
    reviewer_line = f"\n👤 بررسی‌کننده: <code>{reviewer}</code>" if reviewer else ""
    status_fa = STATUS_FA.get(
        str(order.get("status") or "").lower(), str(order.get("status") or "—")
    )
    await query.answer(
        "این سفارش قبلاً بررسی شده است و دوباره قابل تایید/رد نیست.",
        show_alert=True,
    )
    try:
        await query.edit_message_text(
            f"🔒 سفارش #{order_id} قبلاً بررسی شده است.\n\n"
            f"📌 وضعیت: <b>{status_fa}</b>{reviewer_line}\n\n"
            "برای جلوگیری از تایید یا رد دوباره، این پیام قفل شد.",
            parse_mode="HTML",
        )
    except Exception:
        pass


async def approve_order(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """تایید پرداخت و فعال‌سازی اشتراک (فقط یک‌بار برای هر سفارش)."""
    query = update.callback_query
    admin_id = update.effective_user.id
    if not is_admin(admin_id):
        await query.answer("⛔ دسترسی ندارید", show_alert=True)
        return

    try:
        order_id = int(query.data.split(":", 1)[1])
    except (IndexError, ValueError):
        await query.answer("درخواست نامعتبر", show_alert=True)
        return

    db = context.bot_data["db"]
    order = await db.get_order(order_id)
    if not order:
        await query.answer("سفارش یافت نشد", show_alert=True)
        await query.edit_message_text(f"❌ سفارش #{order_id} یافت نشد.")
        return

    if not _is_reviewable(order):
        await _answer_already_handled(update, context, order, order_id)
        return

    claimed = await db.claim_order_for_review(order_id, admin_id)
    if not claimed:
        fresh = await db.get_order(order_id) or order
        await _answer_already_handled(update, context, fresh, order_id)
        return

    await query.answer()
    from handlers.shop import activate_subscription

    success = await activate_subscription(context, order["user_id"], order_id)

    if success:
        await query.edit_message_text(
            f"✅ سفارش #{order_id} تایید و اشتراک فعال شد.\n"
            f"👤 ادمین: {_admin_name(update)}\n"
            "🔔 بقیه ادمین‌ها مطلع شدند."
        )
        fresh = await db.get_order(order_id) or order
        await _notify_other_admins(
            context,
            actor_id=admin_id,
            order=fresh,
            action_fa="تایید شد",
            actor_name=_admin_name(update),
        )
    else:
        await db.release_order_claim(order_id, admin_id)
        await query.edit_message_text(
            f"❌ خطا در فعال‌سازی سفارش #{order_id}.\n"
            "سفارش در صف بررسی باقی ماند و قفل آن آزاد شد."
        )


async def reject_order(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """رد سفارش (فقط یک‌بار برای هر سفارش)."""
    query = update.callback_query
    admin_id = update.effective_user.id
    if not is_admin(admin_id):
        await query.answer("⛔ دسترسی ندارید", show_alert=True)
        return

    try:
        order_id = int(query.data.split(":", 1)[1])
    except (IndexError, ValueError):
        await query.answer("درخواست نامعتبر", show_alert=True)
        return

    db = context.bot_data["db"]
    order = await db.get_order(order_id)
    if not order:
        await query.answer("سفارش یافت نشد", show_alert=True)
        await query.edit_message_text("❌ سفارش یافت نشد.")
        return

    if not _is_reviewable(order):
        await _answer_already_handled(update, context, order, order_id)
        return

    claimed = await db.claim_order_for_review(order_id, admin_id)
    if not claimed:
        fresh = await db.get_order(order_id) or order
        await _answer_already_handled(update, context, fresh, order_id)
        return

    await query.answer()
    await db.update_order_status(order_id, "failed")
    await db.update_order_payments_status(order_id, "failed")

    try:
        await context.bot.send_message(
            chat_id=order["user_id"],
            text=(
                f"❌ <b>پرداخت تایید نشد</b>\n\n"
                f"سفارش شماره <code>{order_id}</code> رد شد.\n\n"
                f"اگر واریز انجام شده، با پشتیبانی تماس بگیرید."
            ),
            parse_mode="HTML",
            reply_markup=await user_menu_keyboard(context.bot_data["db"], order["user_id"]),
        )
    except Exception:
        pass

    await query.edit_message_text(
        f"❌ سفارش #{order_id} رد شد.\n"
        f"👤 ادمین: {_admin_name(update)}\n"
        "🔔 بقیه ادمین‌ها مطلع شدند."
    )
    fresh = await db.get_order(order_id) or {**order, "status": "failed"}
    await _notify_other_admins(
        context,
        actor_id=admin_id,
        order=fresh,
        action_fa="رد شد",
        actor_name=_admin_name(update),
    )


async def ban_user(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """مسدود کردن کاربر"""
    query = update.callback_query
    if not is_admin(update.effective_user.id):
        await query.answer("⛔ دسترسی ندارید", show_alert=True)
        return

    await query.answer()
    target_id = int(query.data.split(":", 1)[1])
    db = context.bot_data["db"]
    await db.ban_user(target_id)
    await query.edit_message_text(f"🚫 کاربر {target_id} مسدود شد.")


async def unban_user(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """رفع مسدودی کاربر"""
    query = update.callback_query
    if not is_admin(update.effective_user.id):
        await query.answer("⛔ دسترسی ندارید", show_alert=True)
        return

    await query.answer()
    target_id = int(query.data.split(":", 1)[1])
    db = context.bot_data["db"]
    await db.unban_user(target_id)
    await query.edit_message_text(f"✅ مسدودی کاربر {target_id} رفع شد.")
