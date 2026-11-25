"""نقطه ورود ربات Falcon VPN — فقط Polling، یک نمونه"""
from __future__ import annotations

import atexit
import logging
import os
import sys
from pathlib import Path

from telegram import Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    MessageHandler,
    filters,
)

from config import (
    ADMIN_IDS,
    NOTIFY_IDS,
    DB_PATH,
    MARZBAN_PASSWORD,
    MARZBAN_URL,
    MARZBAN_USERNAME,
    TOKEN,
)
from database import Database
from marzban_api import MarzbanAPI

# ── لاگ کامل در ترمینال ──
logging.basicConfig(
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    level=logging.INFO,
    handlers=[logging.StreamHandler(sys.stdout)],
    force=True,
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logging.getLogger("telegram.ext._updater").setLevel(logging.INFO)
logging.getLogger("telegram.ext._application").setLevel(logging.INFO)

logger = logging.getLogger("falcon")

LOCK_FILE = Path(__file__).resolve().parent / ".bot.lock"


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except SystemError:
        # ویندوز/پایتون ۳.۱۰ برای PID ناموجود SystemError می‌دهد
        return False
    except OSError:
        return False
    return True


def acquire_single_instance_lock() -> None:
    """جلوگیری از اجرای همزمان چند نمونه (علت اصلی Conflict)."""
    if LOCK_FILE.exists():
        try:
            old_pid = int(LOCK_FILE.read_text(encoding="utf-8").strip())
        except ValueError:
            old_pid = 0
        if old_pid and _pid_alive(old_pid) and old_pid != os.getpid():
            logger.error(
                "ربات از قبل در حال اجراست (PID=%s). همین نمونه را ببندید "
                "یا فایل قفل را پاک کنید: %s",
                old_pid,
                LOCK_FILE,
            )
            sys.exit(1)
        logger.warning("قفل قدیمی (PID=%s) منقضی شده — ادامه می‌دهیم", old_pid)

    LOCK_FILE.write_text(str(os.getpid()), encoding="utf-8")

    def _release() -> None:
        try:
            if LOCK_FILE.exists() and LOCK_FILE.read_text(encoding="utf-8").strip() == str(
                os.getpid()
            ):
                LOCK_FILE.unlink(missing_ok=True)
        except OSError:
            pass

    atexit.register(_release)


async def post_init(app: Application) -> None:
    """حذف webhook + دیتابیس + Marzban"""
    # فقط Polling — webhook را پاک کن تا Conflict نیاید
    wh = await app.bot.delete_webhook(drop_pending_updates=True)
    logger.info("Webhook حذف شد (نتیجه=%s) — حالت: Polling", wh)

    me = await app.bot.get_me()
    logger.info("ربات متصل شد: @%s (id=%s)", me.username, me.id)

    db = Database(DB_PATH)
    await db.connect()
    app.bot_data["db"] = db
    logger.info("دیتابیس: %s", DB_PATH)

    logger.info(
        "اتصال به Marzban: url=%s user=%s",
        MARZBAN_URL,
        MARZBAN_USERNAME,
    )
    marzban = MarzbanAPI(MARZBAN_URL, MARZBAN_USERNAME, MARZBAN_PASSWORD)
    if not await marzban.login():
        logger.error(
            "اتصال به پنل Marzban ناموفق بود — ساخت کانفیگ کار نمی‌کند. "
            "MARZBAN_URL / USERNAME / PASSWORD را در .env چک کنید."
        )
    else:
        logger.info("ورود به Marzban موفق — inbounds=%s", marzban.inbounds)
    app.bot_data["marzban"] = marzban

    logger.info("ادمین‌ها: %s", ADMIN_IDS)
    logger.info("🦅 ربات آماده است (فقط یک نمونه / فقط Polling)")


async def post_shutdown(app: Application) -> None:
    """بستن اتصالات هنگام خاموش شدن"""
    db: Database = app.bot_data.get("db")
    if db:
        await db.close()
    marzban: MarzbanAPI = app.bot_data.get("marzban")
    if marzban:
        await marzban.close()
    logger.info("ربات خاموش شد")


async def on_error(update: object, context) -> None:
    """مدیریت خطاهای مدیریت نشده"""
    logger.exception("خطای مدیریت نشده: %s | error=%s", update, context.error)

    for admin_id in NOTIFY_IDS:
        try:
            await context.bot.send_message(
                chat_id=admin_id,
                text=f"⚠️ <b>خطای بحرانی</b>\n\n<code>{context.error}</code>",
                parse_mode="HTML",
            )
        except Exception:
            pass

    if isinstance(update, Update) and update.effective_message:
        try:
            await update.effective_message.reply_text(
                "⚠️ یک خطای موقت رخ داد. لطفاً دوباره تلاش کنید یا /start بزنید."
            )
        except Exception:
            pass


def main() -> None:
    acquire_single_instance_lock()

    from handlers.admin import (
        admin_panel,
        approve_order,
        ban_user,
        reject_order,
        unban_user,
    )
    from handlers.channel import CB_CHECK_JOIN, check_joined_callback
    from handlers.shop import handle_receipt
    from handlers.start import start

    logger.info("شروع ربات Falcon VPN...")
    logger.info("MARZBAN_URL=%s", MARZBAN_URL)

    app = (
        Application.builder()
        .token(TOKEN)
        .post_init(post_init)
        .post_shutdown(post_shutdown)
        .build()
    )
    app.add_error_handler(on_error)

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin_panel))

    app.add_handler(CallbackQueryHandler(check_joined_callback, pattern=f"^{CB_CHECK_JOIN}$"))
    app.add_handler(CallbackQueryHandler(approve_order, pattern=r"^approve:"))
    app.add_handler(CallbackQueryHandler(reject_order, pattern=r"^reject:"))
    app.add_handler(CallbackQueryHandler(ban_user, pattern=r"^ban:"))
    app.add_handler(CallbackQueryHandler(unban_user, pattern=r"^unban:"))

    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    # فقط Polling — بدون webhook
    app.run_polling(
        poll_interval=1.0,
        timeout=30,
        bootstrap_retries=3,
        allowed_updates=Update.ALL_TYPES,
        drop_pending_updates=True,
    )


async def handle_photo(update: Update, context) -> None:
    """رسید عکس — فقط بعد از عضویت کانال"""
    from handlers.channel import require_channel
    from handlers.shop import handle_receipt

    if not await require_channel(update, context):
        return
    await handle_receipt(update, context)


async def handle_text(update: Update, context) -> None:
    """مسیریابی دکمه‌های پایین صفحه"""
    from config import is_admin as check_admin
    from handlers.admin import (
        admin_broadcast,
        admin_panel,
        admin_pending,
        admin_stats,
        admin_users,
        handle_broadcast,
        handle_user_search,
    )
    from handlers.channel import require_channel
    from handlers.dashboard import show_dashboard
    from handlers.shop import (
        cancel_order,
        claim_trial,
        handle_receipt,
        handle_renew_pick,
        pay_card,
        pay_online,
        select_plan,
        show_plans,
        start_renew,
    )
    from handlers.start import start
    from handlers.support import show_help, show_support
    from utils.helpers import user_menu_keyboard
    from utils.keyboard import (
        BTN_ADMIN,
        BTN_ADMIN_BROADCAST,
        BTN_ADMIN_PENDING,
        BTN_ADMIN_STATS,
        BTN_ADMIN_USERS,
        BTN_BACK,
        BTN_BUY,
        BTN_TRIAL,
        BTN_CANCEL,
        BTN_CANCEL_ORDER,
        BTN_DASHBOARD,
        BTN_HELP,
        BTN_NO_REFERRAL,
        BTN_PAY_CARD,
        BTN_PAY_ONLINE,
        BTN_PAY_WALLET,
        BTN_RENEW,
        BTN_SUPPORT,
        BTN_TICKET,
        BTN_WALLET,
        main_menu_keyboard,
        plan_key_from_label,
    )

    text = (update.message.text or "").strip()
    user_id = update.effective_user.id
    db = context.bot_data["db"]
    plans = await db.get_plans_dict(active_only=True)

    if check_admin(user_id):
        if context.user_data.get("broadcast"):
            await handle_broadcast(update, context)
            return
        if context.user_data.get("admin_search"):
            await handle_user_search(update, context)
            return
        if text == BTN_ADMIN:
            await admin_panel(update, context)
            return
        if text == BTN_ADMIN_STATS:
            await admin_stats(update, context)
            return
        if text == BTN_ADMIN_USERS:
            await admin_users(update, context)
            return
        if text == BTN_ADMIN_BROADCAST:
            await admin_broadcast(update, context)
            return
        if text == BTN_ADMIN_PENDING:
            await admin_pending(update, context)
            return

    # قفل کانال برای همه غیر ادمین
    if not await require_channel(update, context):
        return

    from handlers.commerce import (
        ask_ticket,
        cancel_ticket,
        handle_config_name,
        handle_referral_code,
        handle_server,
        pay_wallet,
        save_ticket,
        show_wallet,
    )

    cancel_set = {BTN_CANCEL_ORDER, BTN_CANCEL, BTN_BACK}

    if context.user_data.get("awaiting_ticket"):
        if text in {BTN_CANCEL, BTN_CANCEL_ORDER, BTN_BACK}:
            await cancel_ticket(update, context)
            return
        if text not in {
            BTN_BUY, BTN_TRIAL, BTN_DASHBOARD, BTN_SUPPORT, BTN_TICKET, BTN_WALLET,
            BTN_HELP, BTN_ADMIN, BTN_RENEW,
        }:
            await save_ticket(update, context)
            return
    if context.user_data.get("awaiting_renew_pick") and text not in cancel_set:
        await handle_renew_pick(update, context)
        return
    if context.user_data.get("awaiting_config_name") and text not in cancel_set:
        await handle_config_name(update, context)
        return
    if context.user_data.get("awaiting_server") and text not in cancel_set:
        await handle_server(update, context)
        return
    if context.user_data.get("awaiting_referral") and text not in cancel_set:
        await handle_referral_code(update, context)
        return

    if context.user_data.get("awaiting_receipt"):
        menu_buttons = {
            BTN_BUY, BTN_TRIAL, BTN_DASHBOARD, BTN_SUPPORT, BTN_HELP, BTN_ADMIN, BTN_BACK,
            BTN_CANCEL_ORDER, BTN_CANCEL, BTN_RENEW, BTN_WALLET, BTN_TICKET,
        }
        if text not in menu_buttons and plan_key_from_label(text, plans) is None:
            await handle_receipt(update, context)
            return

    if text == BTN_BUY:
        await show_plans(update, context)
        return
    if text == BTN_TRIAL:
        await claim_trial(update, context)
        return
    if text == BTN_RENEW:
        await start_renew(update, context)
        return
    if text == BTN_DASHBOARD:
        await show_dashboard(update, context)
        return
    if text == BTN_SUPPORT:
        await show_support(update, context)
        return
    if text == BTN_TICKET:
        await ask_ticket(update, context)
        return
    if text == BTN_WALLET:
        await show_wallet(update, context)
        return
    if text == BTN_HELP:
        await show_help(update, context)
        return
    if text == BTN_BACK:
        context.user_data.pop("admin_mode", None)
        from handlers.commerce import clear_checkout_state

        clear_checkout_state(context)
        await start(update, context)
        return

    if plan_key_from_label(text, plans):
        await select_plan(update, context)
        return
    if text == BTN_PAY_WALLET:
        await pay_wallet(update, context)
        return
    if text == BTN_PAY_ONLINE:
        await pay_online(update, context)
        return
    if text == BTN_PAY_CARD:
        await pay_card(update, context)
        return
    if text == BTN_CANCEL_ORDER or text == BTN_CANCEL:
        if context.user_data.get("awaiting_ticket"):
            await cancel_ticket(update, context)
            return
        await cancel_order(update, context)
        return

    await update.message.reply_text(
        "از دکمه‌های منوی پایین استفاده کنید یا /start بزنید.",
        reply_markup=await user_menu_keyboard(context.bot_data["db"], user_id),
    )


if __name__ == "__main__":
    main()
