"""نقطه ورود ربات Falcon VPN — فقط Polling، یک نمونه"""
from __future__ import annotations

import atexit
import logging
import os
import sys
from pathlib import Path

from telegram import BotCommand, Update
from telegram.error import NetworkError, TimedOut
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    MessageHandler,
    TypeHandler,
    filters,
)
from telegram.request import HTTPXRequest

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


BOT_COMMANDS = [
    BotCommand("start", "شروع ربات و منوی اصلی"),
    BotCommand("buy", "خرید سرویس (حجمی / نامحدود)"),
    BotCommand("services", "سرویس های من"),
    BotCommand("dashboard", "داشبورد و کیف پول"),
    BotCommand("support", "پشتیبانی"),
    BotCommand("help", "راهنمای استفاده"),
]


async def register_bot_commands(bot) -> None:
    """منوی دستورات تلگرام (دکمه / و لیست پیشنهادها)."""
    await bot.set_my_commands(BOT_COMMANDS)


async def post_init(app: Application) -> None:
    """حذف webhook + دیتابیس + Marzban"""
    # فقط Polling — webhook را پاک کن تا Conflict نیاید
    wh = await app.bot.delete_webhook(drop_pending_updates=True)
    logger.info("Webhook حذف شد (نتیجه=%s) — حالت: Polling", wh)

    me = await app.bot.get_me()
    logger.info("ربات متصل شد: @%s (id=%s)", me.username, me.id)

    # منوی دستورات تلگرام — همیشه در دکمه / و لیست پیشنهادها دیده می‌شود
    try:
        await register_bot_commands(app.bot)
        logger.info("منوی دستورات ربات ثبت شد (start/buy/services/dashboard/support/help)")
    except Exception:
        logger.warning("ثبت منوی دستورات ربات ناموفق بود", exc_info=True)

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
    err = context.error
    err_text = str(err or "")
    # قطع موقت شبکه تلگرام (ConnectError و مشابه) را به ادمین اسپم نکن
    transient = isinstance(err, (NetworkError, TimedOut)) or (
        "ConnectError" in err_text
        or "ReadError" in err_text
        or "RemoteProtocolError" in err_text
        or "timed out" in err_text.lower()
    )

    if transient:
        logger.warning("خطای موقت شبکه/تلگرام: %s", err)
        return

    logger.exception("خطای مدیریت نشده: %s | error=%s", update, err)
    for admin_id in NOTIFY_IDS:
        try:
            await context.bot.send_message(
                chat_id=admin_id,
                text=f"⚠️ <b>خطای بحرانی</b>\n\n<code>{err}</code>",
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
    from handlers.buy import buy_callback, show_buy_menu
    from handlers.channel import CB_CHECK_JOIN, check_joined_callback
    from handlers.dashboard import dashboard_callback, show_dashboard
    from handlers.payments import payment_callback
    from handlers.services import services_callback, show_services
    from handlers.start import start
    from handlers.support import show_help, show_support
    from handlers.trial import trial_callback

    logger.info("شروع ربات Falcon VPN...")
    logger.info("MARZBAN_URL=%s", MARZBAN_URL)

    # تایم‌اوت بالاتر + ترجیح IPv4 برای پایداری getUpdates روی بعضی VPSها
    import inspect

    httpx_kwargs: dict = {}
    try:
        import httpx

        httpx_kwargs["transport"] = httpx.AsyncHTTPTransport(local_address="0.0.0.0")
    except Exception:
        httpx_kwargs = {}

    req_common = dict(
        connection_pool_size=16,
        connect_timeout=30.0,
        read_timeout=45.0,
        write_timeout=45.0,
        pool_timeout=10.0,
    )
    upd_common = dict(
        connection_pool_size=8,
        connect_timeout=30.0,
        read_timeout=90.0,
        write_timeout=45.0,
        pool_timeout=20.0,
    )
    if "httpx_kwargs" in inspect.signature(HTTPXRequest.__init__).parameters and httpx_kwargs:
        req_common["httpx_kwargs"] = httpx_kwargs
        upd_common["httpx_kwargs"] = httpx_kwargs

    # تایم‌اوت‌ها فقط روی HTTPXRequest تنظیم می‌شوند؛
    # اگر همزمان request instance بدهیم، builder.connect_timeout و مشابه crash می‌دهند.
    tg_request = HTTPXRequest(**req_common)
    tg_updates_request = HTTPXRequest(**upd_common)
    app = (
        Application.builder()
        .token(TOKEN)
        .request(tg_request)
        .get_updates_request(tg_updates_request)
        .post_init(post_init)
        .post_shutdown(post_shutdown)
        .build()
    )
    app.add_error_handler(on_error)

    from handlers.attribution import capture_start_source
    from handlers.gates import maintenance_gate

    # منبع ورود باید حتی در حالت تعمیر و قبل از ساخت کاربر در /start ثبت شود
    app.add_handler(TypeHandler(Update, capture_start_source), group=-2)
    # قبل از همهٔ هندلرها: حالت تعمیر کل ربات را برای غیر ادمین قفل می‌کند
    app.add_handler(TypeHandler(Update, maintenance_gate), group=-1)

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("buy", show_buy_menu))
    app.add_handler(CommandHandler("services", show_services))
    app.add_handler(CommandHandler("dashboard", show_dashboard))
    app.add_handler(CommandHandler("support", show_support))
    app.add_handler(CommandHandler("help", show_help))
    app.add_handler(CommandHandler("admin", admin_panel))

    app.add_handler(CallbackQueryHandler(check_joined_callback, pattern=f"^{CB_CHECK_JOIN}$"))
    app.add_handler(CallbackQueryHandler(approve_order, pattern=r"^approve:"))
    app.add_handler(CallbackQueryHandler(reject_order, pattern=r"^reject:"))
    app.add_handler(CallbackQueryHandler(ban_user, pattern=r"^ban:"))
    app.add_handler(CallbackQueryHandler(unban_user, pattern=r"^unban:"))

    app.add_handler(CallbackQueryHandler(services_callback, pattern=r"^svc:"))
    app.add_handler(CallbackQueryHandler(buy_callback, pattern=r"^buy:"))
    app.add_handler(CallbackQueryHandler(dashboard_callback, pattern=r"^dash:"))
    app.add_handler(CallbackQueryHandler(payment_callback, pattern=r"^pay:"))
    app.add_handler(CallbackQueryHandler(trial_callback, pattern=r"^trial:"))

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
    """مسیریابی دکمه‌های پایین صفحه و ورودی‌های متنی."""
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
    from handlers.buy import handle_config_name_text, handle_quantity_text
    from handlers.channel import require_channel
    from handlers.commerce import show_wallet
    from handlers.dashboard import handle_topup_amount, show_dashboard
    from handlers.services import show_services
    from handlers.shop import handle_receipt
    from handlers.start import start
    from handlers.support import show_help, show_support
    from handlers.trial import claim_trial
    from utils.helpers import user_menu_keyboard
    from utils.keyboard import (
        BTN_ADMIN,
        BTN_ADMIN_BROADCAST,
        BTN_ADMIN_PENDING,
        BTN_ADMIN_STATS,
        BTN_ADMIN_USERS,
        BTN_BACK,
        BTN_BUY,
        BTN_CANCEL,
        BTN_CANCEL_ORDER,
        BTN_DASHBOARD,
        BTN_HELP,
        BTN_SERVICES,
        BTN_SUPPORT,
        BTN_TRIAL,
        BTN_WALLET,
        main_menu_keyboard,
    )

    text = (update.message.text or "").strip()
    user_id = update.effective_user.id
    db = context.bot_data["db"]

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

    cancel_set = {BTN_CANCEL_ORDER, BTN_CANCEL, BTN_BACK}

    if context.user_data.get("awaiting_quantity") and text not in cancel_set:
        await handle_quantity_text(update, context)
        return
    if context.user_data.get("awaiting_config_name") and text not in cancel_set:
        await handle_config_name_text(update, context)
        return
    if context.user_data.get("awaiting_extra_gb") and text not in cancel_set:
        from handlers.services import handle_extra_gb_text

        await handle_extra_gb_text(update, context)
        return
    if context.user_data.get("awaiting_topup_amount") and text not in cancel_set:
        await handle_topup_amount(update, context)
        return

    if context.user_data.get("awaiting_receipt"):
        menu_buttons = {
            BTN_BUY, BTN_TRIAL, BTN_DASHBOARD, BTN_SUPPORT, BTN_HELP, BTN_ADMIN,
            BTN_BACK, BTN_CANCEL_ORDER, BTN_CANCEL, BTN_WALLET, BTN_SERVICES,
        }
        if text not in menu_buttons:
            await handle_receipt(update, context)
            return

    if text == BTN_BUY:
        from handlers.buy import show_buy_menu

        await show_buy_menu(update, context)
        return
    if text == BTN_SERVICES:
        await show_services(update, context)
        return
    if text == BTN_TRIAL:
        await claim_trial(update, context)
        return
    if text == BTN_DASHBOARD:
        await show_dashboard(update, context)
        return
    if text == BTN_SUPPORT:
        await show_support(update, context)
        return
    if text == BTN_WALLET:
        await show_wallet(update, context)
        return
    if text == BTN_HELP:
        await show_help(update, context)
        return
    if text == BTN_BACK:
        context.user_data.pop("admin_mode", None)
        from handlers.buy import clear_buy_state

        clear_buy_state(context)
        context.user_data.pop("awaiting_receipt", None)
        context.user_data.pop("awaiting_extra_gb", None)
        context.user_data.pop("addvol_username", None)
        await start(update, context)
        return
    if text == BTN_CANCEL_ORDER or text == BTN_CANCEL:
        from handlers.shop import cancel_order

        await cancel_order(update, context)
        return

    await update.message.reply_text(
        "از دکمه‌های منوی پایین استفاده کنید یا /start بزنید.",
        reply_markup=await user_menu_keyboard(db, user_id),
    )


if __name__ == "__main__":
    main()
