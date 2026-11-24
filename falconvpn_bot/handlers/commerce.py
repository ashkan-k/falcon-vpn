"""نام کانفیگ، کد دعوت، کیف پول، تیکت و پرداخت از کیف پول."""
from __future__ import annotations

import logging
import re

from telegram import ReplyKeyboardMarkup, Update
from telegram.ext import ContextTypes

from config import format_price
from utils.helpers import sanitize_config_name, user_menu_keyboard
from utils.keyboard import (
    BTN_CANCEL_ORDER,
    BTN_NO_REFERRAL,
    BTN_PAY_CARD,
    BTN_PAY_ONLINE,
    BTN_PAY_WALLET
)

logger = logging.getLogger(__name__)


def parse_invite_code(text: str) -> int | None:
    raw = (text or "").strip()
    m = re.fullmatch(r"(?:ref[_-]?)?(\d{5,15})", raw, flags=re.I)
    if not m:
        return None
    return int(m.group(1))


def clear_checkout_state(context: ContextTypes.DEFAULT_TYPE, *, keep_plan: bool = False) -> None:
    """وضعیت خرید قبلی (از جمله منتظر رسید) را پاک می‌کند."""
    keys = [
        "awaiting_receipt",
        "awaiting_receipt_order_id",
        "shown_card_id",
        "awaiting_config_name",
        "awaiting_server",
        "awaiting_referral",
        "awaiting_discount",
        "awaiting_ticket",
        "awaiting_renew_pick",
        "awaiting_renew_plan",
        "discount",
        "config_name",
        "checkout_server",
        "checkout_referrer_id",
        "server_choices",
        "renew_choices",
        "renew_username",
        "checkout_mode",
        "order_id",
    ]
    if not keep_plan:
        keys.append("plan_key")
    for key in keys:
        context.user_data.pop(key, None)


async def ask_config_name(update: Update, context: ContextTypes.DEFAULT_TYPE, plan_key: str) -> None:
    db = context.bot_data["db"]
    user_id = update.effective_user.id
    # سفارش باز قبلی بدون رسید را ببند تا عکس به سفارش کهنه نرود
    try:
        await db.cancel_open_checkouts(user_id)
    except Exception:
        logger.warning("لغو سفارش‌های باز کاربر %s ناموفق بود", user_id)
    clear_checkout_state(context)
    context.user_data["plan_key"] = plan_key
    context.user_data["awaiting_config_name"] = True
    await update.message.reply_text(
        "یک نام برای کانفیگ خود انتخاب کنید\nفقط حروف انگلیسی",
        reply_markup=ReplyKeyboardMarkup([[BTN_CANCEL_ORDER]], resize_keyboard=True),
    )


async def handle_config_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = (update.message.text or "").strip()
    name = sanitize_config_name(text)
    if not name:
        await update.message.reply_text(
            "فقط حروف انگلیسی بفرستید.\n"
            "یک نام برای کانفیگ خود انتخاب کنید\nفقط حروف انگلیسی"
        )
        return
    context.user_data["config_name"] = name
    context.user_data["awaiting_config_name"] = False
    db = context.bot_data["db"]
    servers = await db.list_servers()
    if len(servers) > 1:
        context.user_data["awaiting_server"] = True
        context.user_data["server_choices"] = {(s.get("location") or s.get("name")): s for s in servers}
        rows = [[label] for label in context.user_data["server_choices"]]
        rows.append([BTN_CANCEL_ORDER])
        await update.message.reply_text(
            "لوکیشن سرور را انتخاب کنید:",
            reply_markup=ReplyKeyboardMarkup(rows, resize_keyboard=True),
        )
        return
    context.user_data["checkout_server"] = servers[0] if servers else None
    await ask_referral_code(update, context)


async def handle_server(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    label = (update.message.text or "").strip()
    chosen = (context.user_data.get("server_choices") or {}).get(label)
    if not chosen:
        await update.message.reply_text("این لوکیشن در لیست نیست.")
        return
    context.user_data["awaiting_server"] = False
    context.user_data["checkout_server"] = chosen
    await ask_referral_code(update, context)


async def ask_referral_code(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """هر خرید کد دعوت جداگانه پرسیده می‌شود (می‌تواند هر بار کد شخص دیگری باشد)."""
    db = context.bot_data["db"]
    server = context.user_data.get("checkout_server")
    context.user_data.pop("checkout_referrer_id", None)

    settings = await db.get_settings(["referral_enabled", "referral_percent"])
    if not db.setting_bool(settings.get("referral_enabled"), True):
        await finish_checkout(update, context, server)
        return

    try:
        percent = int(str(settings.get("referral_percent") or "10").strip() or "10")
    except ValueError:
        percent = 10
    example = (35_000 * max(0, percent)) // 100

    context.user_data["awaiting_referral"] = True
    is_renew = bool((context.user_data.get("renew_username") or "").strip())
    order_word = "تمدید" if is_renew else "خرید"
    await update.message.reply_text(
        f"🎁 <b>کد دعوت برای این {order_word}</b>\n\n"
        f"اگر می‌خواهید پاداش این {order_word} به کسی برسد، کد دعوت او را بفرستید "
        "(مثلاً <code>ref_123456789</code>).\n\n"
        f"با پرداخت موفق این سفارش، حدود <b>{percent}٪</b> مبلغ "
        f"به کیف پول همان شخص واریز می‌شود "
        f"(مثلاً ۳۵٬۰۰۰ تومانی ← حدود <b>{format_price(example)} تومان</b>).\n"
        f"هر بار می‌توانید کد شخص دیگری را بزنید؛ پاداش فقط برای همان {order_word} است.\n"
        "موجودی کیف پول صرفاً برای خرید اشتراک VPN در همین ربات قابل استفاده است "
        "و امکان برداشت نقدی ندارد.\n\n"
        "اگر کد ندارید، «کد دعوت ندارم» را بزنید.",
        parse_mode="HTML",
        reply_markup=ReplyKeyboardMarkup(
            [[BTN_NO_REFERRAL], [BTN_CANCEL_ORDER]],
            resize_keyboard=True,
        ),
    )


async def handle_referral_code(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = (update.message.text or "").strip()
    user_id = update.effective_user.id
    db = context.bot_data["db"]
    server = context.user_data.get("checkout_server")

    if text == BTN_NO_REFERRAL:
        context.user_data["awaiting_referral"] = False
        context.user_data.pop("checkout_referrer_id", None)
        await finish_checkout(update, context, server)
        return

    referrer_id = parse_invite_code(text)
    if not referrer_id:
        await update.message.reply_text(
            "کد دعوت معتبر نیست.\n"
            "فرمت درست مثل: <code>ref_123456789</code>\n"
            "یا دکمه «کد دعوت ندارم» را بزنید.",
            parse_mode="HTML",
        )
        return
    if referrer_id == user_id:
        await update.message.reply_text(
            "نمی‌توانید کد دعوت خودتان را بزنید.\n"
            "کد شخص دیگری بفرستید یا «کد دعوت ندارم» را بزنید."
        )
        return
    referrer = await db.get_user(referrer_id)
    if not referrer:
        await update.message.reply_text(
            "این کد متعلق به کاربر ثبت‌شده‌ای نیست.\n"
            "دوباره بفرستید یا «کد دعوت ندارم» را بزنید."
        )
        return

    context.user_data["checkout_referrer_id"] = referrer_id
    context.user_data["awaiting_referral"] = False
    # آخرین معرف برای نمایش در پنل (پاداش از روی سفارش محاسبه می‌شود)
    await db.set_referred_by(user_id, referrer_id)
    await update.message.reply_text(
        "✅ کد دعوت برای <b>همین خرید</b> ثبت شد.\n"
        "بعد از پرداخت موفق، درصد تعیین‌شده به کیف پول همان شخص واریز و به او پیام داده می‌شود.",
        parse_mode="HTML",
    )
    await finish_checkout(update, context, server)


async def finish_checkout(update: Update, context: ContextTypes.DEFAULT_TYPE, server: dict | None) -> None:
    from handlers.shop import _bot_settings, _is_on

    db = context.bot_data["db"]
    user_id = update.effective_user.id
    plan_key = context.user_data.get("plan_key")
    plan = await db.get_plan(plan_key) if plan_key else None
    if not plan:
        await update.message.reply_text("پلن پیدا نشد.", reply_markup=await user_menu_keyboard(context.bot_data["db"], user_id))
        return

    price = int(plan["price"])
    config_name = context.user_data.pop("config_name", None)
    context.user_data.pop("discount", None)
    referral_user_id = context.user_data.pop("checkout_referrer_id", None)
    if referral_user_id:
        try:
            referral_user_id = int(referral_user_id)
        except (TypeError, ValueError):
            referral_user_id = None

    try:
        await db.cancel_open_checkouts(user_id)
    except Exception:
        logger.warning("لغو سفارش‌های باز قبل از فاکتور برای %s ناموفق بود", user_id)

    renew_username = (context.user_data.get("renew_username") or "").strip() or None
    is_renew = bool(renew_username)
    order_id = await db.create_order(
        user_id=user_id,
        plan_name=plan["id"],
        amount=price,
        payment_method="pending",
        server_id=int(server["id"]) if server else None,
        config_name=None if is_renew else config_name,
        referral_user_id=referral_user_id,
        renew_username=renew_username,
    )
    context.user_data["order_id"] = order_id
    context.user_data["plan_key"] = plan["id"]
    context.user_data.pop("checkout_server", None)
    context.user_data.pop("awaiting_receipt", None)
    context.user_data.pop("awaiting_receipt_order_id", None)

    if price == 0:
        from handlers.shop import activate_subscription

        ok = await activate_subscription(context, user_id, order_id)
        await update.message.reply_text(
            ("تمدید رایگان انجام شد." if is_renew else "سفارش رایگان فعال شد.")
            if ok
            else "فعال‌سازی ناموفق بود.",
            reply_markup=await user_menu_keyboard(context.bot_data["db"], user_id),
        )
        return

    settings = await _bot_settings(context)
    wallet = await db.get_wallet(user_id)
    rows = []
    # همیشه گزینه کیف پول کنار بقیه روش‌ها
    rows.append([BTN_PAY_WALLET])
    if _is_on(settings, "online_payment_enabled", True):
        rows.append([BTN_PAY_ONLINE])
    if _is_on(settings, "card_payment_enabled", True):
        rows.append([BTN_PAY_CARD])
    rows.append([BTN_CANCEL_ORDER])
    location = ""
    if server:
        location = f"📍 لوکیشن: <b>{server.get('location') or server.get('name')}</b>\n"
    if is_renew:
        name_line = f"👤 کانفیگ تمدیدی: <code>{renew_username}</code>\n"
        title = "🧾 <b>فاکتور تمدید اشتراک</b>"
        note = (
            "پس از پرداخت، همان کانفیگ تمدید می‌شود "
            "(حجم مصرفی ریست، حجم و مدت پلن جدید اعمال می‌شود)."
        )
    else:
        name_line = (
            f"🏷 نام کانفیگ: <code>falcon_{user_id}_{config_name}</code>\n"
            if config_name
            else ""
        )
        title = "🧾 <b>فاکتور خرید</b>"
        note = ""
    await update.message.reply_text(
        f"{title}\n\n"
        f"📦 پلن: {plan.get('emoji', '')} <b>{plan['name']}</b>\n"
        f"📊 حجم: <b>{plan['data_limit_gb']} گیگابایت</b>\n"
        f"📅 مدت: <b>{plan['days']} روز</b>\n"
        f"{location}{name_line}"
        f"💰 مبلغ قابل پرداخت: <b>{format_price(price)} تومان</b>\n"
        f"👛 موجودی کیف پول شما: <b>{format_price(wallet)} تومان</b>\n"
        f"🆔 شماره سفارش: <code>{order_id}</code>\n"
        + (f"\n{note}\n" if note else "\n")
        + "\n"
        f"<b>روش پرداخت را انتخاب کنید:</b>\n"
        f"• <b>کیف پول</b>: اگر موجودی کافی باشد، همان لحظه فعال می‌شود "
        f"(موجودی صرفاً برای خرید داخل ربات است).\n"
        f"• <b>پرداخت آنلاین</b>: وارد فروشگاه می‌شوید، به درگاه فینوپال منتقل می‌شوید "
        f"و بعد از پرداخت نتیجه همین‌جا ارسال می‌شود.\n"
        f"• <b>کارت به کارت</b>: واریز دستی و ارسال رسید برای تایید ادمین.",
        reply_markup=ReplyKeyboardMarkup(rows, resize_keyboard=True),
        parse_mode="HTML",
    )


async def pay_wallet(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """پرداخت کامل از کیف پول (غیرقابل برداشت نقدی)."""
    from handlers.shop import activate_subscription

    db = context.bot_data["db"]
    user_id = update.effective_user.id
    order_id = context.user_data.get("order_id")
    order = await db.get_order(order_id) if order_id else None
    if not order or int(order["user_id"]) != user_id:
        await update.message.reply_text("سفارش پیدا نشد.", reply_markup=await user_menu_keyboard(context.bot_data["db"], user_id))
        return
    if order.get("status") == "paid":
        await update.message.reply_text("این سفارش قبلاً فعال شده است.", reply_markup=await user_menu_keyboard(context.bot_data["db"], user_id))
        return
    amount = int(order["amount"] or 0)
    if amount <= 0:
        await update.message.reply_text("مبلغ سفارش نامعتبر است.")
        return
    wallet = await db.get_wallet(user_id)
    if wallet < amount:
        await update.message.reply_text(
            f"موجودی کیف پول کافی نیست.\n\n"
            f"مبلغ سفارش: <b>{format_price(amount)} تومان</b>\n"
            f"موجودی شما: <b>{format_price(wallet)} تومان</b>\n\n"
            f"می‌توانید «پرداخت آنلاین» را بزنید تا از درگاه فروشگاه پرداخت کنید، "
            f"یا از کارت به کارت استفاده کنید.",
            parse_mode="HTML",
            reply_markup=ReplyKeyboardMarkup(
                [[BTN_PAY_ONLINE], [BTN_PAY_CARD], [BTN_CANCEL_ORDER]],
                resize_keyboard=True,
            ),
        )
        return
    if not await db.try_debit_wallet(user_id, amount):
        await update.message.reply_text(
            "کسر از کیف پول ناموفق بود. دوباره تلاش کنید.",
            reply_markup=await user_menu_keyboard(context.bot_data["db"], user_id),
        )
        return
    await db.create_payment(order_id, "wallet")
    ok = await activate_subscription(context, user_id, order_id)
    if not ok:
        await db.add_wallet(user_id, amount)
        await update.message.reply_text(
            "فعال‌سازی ناموفق بود. مبلغ به کیف پول برگردانده شد.",
            reply_markup=await user_menu_keyboard(context.bot_data["db"], user_id),
        )
        return
    context.user_data.pop("order_id", None)


pay_balance = pay_wallet


async def show_wallet(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db = context.bot_data["db"]
    user_id = update.effective_user.id
    await db.create_user(
        user_id,
        update.effective_user.username,
        update.effective_user.first_name,
    )
    settings = await db.get_settings(["referral_enabled", "referral_percent"])
    enabled = db.setting_bool(settings.get("referral_enabled"), True)
    percent = await db.get_referrer_percent(user_id)
    wallet = await db.get_wallet(user_id)
    code = f"ref_{user_id}"

    wallet_note = (
        "موجودی کیف پول صرفاً برای خرید اشتراک VPN در همین ربات قابل استفاده است "
        "و امکان برداشت نقدی ندارد."
    )
    if not enabled or percent <= 0:
        body = (
            f"💰 <b>کد دعوت شما</b>\n\n"
            f"<code>{code}</code>\n\n"
            f"سیستم دعوت فعلاً غیرفعال است.\n"
            f"موجودی کیف پول: <b>{format_price(wallet)} تومان</b>\n"
            f"{wallet_note}"
        )
    else:
        body = (
            f"💰 <b>کد دعوت شما</b>\n\n"
            f"<code>{code}</code>\n\n"
            f"این کد را به دوستتان بدهید تا هنگام هر خرید وارد کند.\n"
            f"اگر در یک خرید کد شما را بزند، حدود <b>{percent}٪</b> همان خرید "
            f"به کیف پول شما اضافه می‌شود.\n\n"
            f"موجودی کیف پول: <b>{format_price(wallet)} تومان</b>\n"
            f"{wallet_note}"
        )
    await update.message.reply_text(
        body,
        parse_mode="HTML",
        reply_markup=await user_menu_keyboard(context.bot_data["db"], user_id),
    )


show_reseller = show_wallet


async def ask_ticket(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    from utils.keyboard import BTN_CANCEL

    # فقط حالت تیکت؛ نباید کیبورد «لغو سفارش» نشان داده شود
    context.user_data.pop("awaiting_config_name", None)
    context.user_data.pop("awaiting_server", None)
    context.user_data.pop("awaiting_referral", None)
    context.user_data.pop("awaiting_renew_pick", None)
    context.user_data["awaiting_ticket"] = True
    await update.message.reply_text(
        "🎫 <b>ثبت تیکت پشتیبانی</b>\n\n"
        "متن درخواست یا مشکل خود را در <b>یک پیام</b> بفرستید.\n"
        "برای انصراف، دکمه زیر را بزنید.",
        parse_mode="HTML",
        reply_markup=ReplyKeyboardMarkup([[BTN_CANCEL]], resize_keyboard=True),
    )


async def cancel_ticket(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data.pop("awaiting_ticket", None)
    await update.message.reply_text(
        "ثبت تیکت لغو شد.",
        reply_markup=await user_menu_keyboard(context.bot_data["db"], update.effective_user.id),
    )


async def save_ticket(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    from utils.keyboard import BTN_CANCEL, BTN_CANCEL_ORDER

    body = (update.message.text or "").strip()
    user_id = update.effective_user.id
    if body in {BTN_CANCEL, BTN_CANCEL_ORDER}:
        await cancel_ticket(update, context)
        return
    if len(body) < 3:
        await update.message.reply_text("متن تیکت خیلی کوتاه است.")
        return
    ticket_id = await context.bot_data["db"].open_ticket(user_id, "پشتیبانی", body)
    context.user_data["awaiting_ticket"] = False
    await update.message.reply_text(
        f"🎫 تیکت #{ticket_id} ثبت شد. پاسخ از همین ربات می‌آید.",
        reply_markup=await user_menu_keyboard(context.bot_data["db"], user_id),
    )


async def marzban_for_order(context: ContextTypes.DEFAULT_TYPE, order: dict):
    from marzban_api import MarzbanAPI

    default = context.bot_data["marzban"]
    server_id = order.get("server_id")
    if not server_id:
        return default, False
    row = await context.bot_data["db"]._fetchone(
        "SELECT * FROM panel_vpnserver WHERE id = ? AND is_active = 1",
        (server_id,),
    )
    if not row:
        return default, False
    api = MarzbanAPI(str(row["api_url"]).rstrip("/"), row["username"], row["password"])
    api.sale_tag = row["inbound_tag"] or "VLESS_REALITY_443"
    if not await api.login():
        await api.close()
        return default, False
    return api, True
