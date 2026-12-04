"""سینک پلن‌ها با فروشگاه ووکامرس و ثبت خرید فینوپال."""
from __future__ import annotations

import hmac
import json
import logging
import re
from datetime import datetime, timedelta

from django.db import connection, transaction
from django.utils import timezone

from .marzban import generate_marzban_username
from .models import BotSetting, BotUser, Order, Payment, Plan, VpnServer
from .referral import apply_referral_reward
from .services import client_for, direct_from_result, issue_invoice, link_message

logger = logging.getLogger(__name__)

SECRET_HEADER = "X-Falcon-Secret"
SESSION_HOURS = 12


def authorized(request) -> bool:
    secret = (BotSetting.get("wp_sync_secret", "") or "").strip()
    given = (request.headers.get(SECRET_HEADER) or "").strip()
    if not secret or not given:
        return False
    return hmac.compare_digest(secret, given)


def plans_payload() -> list[dict]:
    from .plan_volume import is_trial_plan

    rows = []
    for plan in Plan.objects.all():
        if is_trial_plan(plan_id=plan.id):
            # تست رایگان فقط داخل ربات؛ به فروشگاه وردپرس نمی‌رود
            continue
        if getattr(plan, "bot_only", False):
            # کاتالوگ داخلی ربات (حجمی/نامحدود) در فروشگاه نمایش داده نمی‌شود
            continue
        rows.append(
            {
                "id": plan.id,
                "name": plan.name,
                "data_limit_gb": int(plan.data_limit_gb),
                "days": int(plan.days),
                "price": int(plan.price),
                "emoji": plan.emoji or "⚡",
                "is_active": bool(plan.is_active),
                "sort_order": int(plan.sort_order or 0),
            }
        )
    return rows


def push_plans_to_wordpress() -> tuple[bool, str]:
    site = (BotSetting.get("wp_site_url", "") or "").strip().rstrip("/")
    secret = (BotSetting.get("wp_sync_secret", "") or "").strip()
    if not site:
        return False, "آدرس فروشگاه در تنظیمات پرداخت خالی است."
    if not secret:
        return False, "کلید مشترک فروشگاه خالی است."
    if not site.startswith("http://") and not site.startswith("https://"):
        return False, "آدرس فروشگاه باید با http:// یا https:// شروع شود."

    try:
        import requests
    except ImportError:
        return False, "کتابخانه requests نصب نیست."

    url = site + "/wp-json/falconvpn/v1/sync-plans"
    try:
        resp = requests.post(
            url,
            json={"plans": plans_payload()},
            headers={SECRET_HEADER: secret, "Accept": "application/json"},
            timeout=25,
        )
    except Exception as exc:
        logger.warning("سینک پلن با فروشگاه ناموفق: %s", exc)
        return False, f"اتصال به فروشگاه برقرار نشد: {exc}"

    if resp.status_code != 200:
        return False, f"فروشگاه پاسخ {resp.status_code} داد: {resp.text[:240]}"
    try:
        data = resp.json()
    except ValueError:
        return False, "پاسخ فروشگاه قابل خواندن نبود."
    count = data.get("count", 0)
    return True, f"پلن‌ها در فروشگاه همگام شد ({count} پلن)."


def push_plans_after_change(request) -> None:
    """اگر آدرس فروشگاه پر باشد، بعد از تغییر پلن سینک را صدا می‌زند."""
    from django.contrib import messages

    site = (BotSetting.get("wp_site_url", "") or "").strip()
    if not site:
        return
    ok, detail = push_plans_to_wordpress()
    if not ok:
        messages.warning(request, "در ربات ذخیره شد، اما همگام‌سازی فروشگاه ناموفق بود: " + detail)


def request_json(request) -> dict:
    try:
        data = json.loads((request.body or b"{}").decode("utf-8") or "{}")
    except (UnicodeDecodeError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _as_aware(value):
    if not value:
        return None
    if isinstance(value, str):
        text = value.strip().replace("Z", "")
        try:
            value = datetime.fromisoformat(text)
        except ValueError:
            return None
    if timezone.is_naive(value):
        value = timezone.make_aware(value, timezone.get_current_timezone())
    return value


def _config_names(order_id: int, quantity: int = 1) -> list[str]:
    """نام‌های کانفیگ سفارش (یک نام پایه یا چند نام جدا) را برمی‌گرداند."""
    try:
        with connection.cursor() as cur:
            cur.execute(
                "SELECT config_name, config_names FROM orders WHERE id = %s", [order_id]
            )
            row = cur.fetchone()
    except Exception:
        return []
    if not row:
        return []
    base_raw, names_raw = row[0], row[1] if len(row) > 1 else None
    cleaned: list[str] = []
    if names_raw:
        try:
            values = json.loads(names_raw)
        except (TypeError, ValueError):
            values = []
        if isinstance(values, list):
            for value in values:
                name = str(value).strip().lower()
                if re.fullmatch(r"[a-z]{2,20}", name) and name not in cleaned:
                    cleaned.append(name)
    if cleaned:
        return cleaned[: max(1, quantity)]
    base = str(base_raw or "").strip().lower()
    if re.fullmatch(r"[a-z]{2,20}", base):
        return [base]
    return []


def _create_vpns(order: Order, plan: dict) -> tuple[list[tuple[str, str]], str]:
    """ساخت/تمدید کانفیگ‌ها؛ برای هر تعداد، یک کانفیگ جدا."""
    server = VpnServer.objects.filter(id=order.server_id).first() if order.server_id else None
    client = client_for(server)
    if not client.configured:
        return [], "تنظیمات Marzban در پنل کامل نیست."

    from .plan_volume import plan_data_limit_bytes

    limit_bytes = plan_data_limit_bytes(plan)
    renew_username = (getattr(order, "renew_username", None) or "").strip()
    if renew_username:
        result = client.renew_user(
            renew_username,
            plan["data_limit_gb"],
            plan["days"],
            data_limit_bytes=limit_bytes,
        )
        if not result:
            return [], f"تمدید کانفیگ {renew_username} در سرور ناموفق بود."
        link = direct_from_result(result, client, renew_username) or ""
        return [(renew_username, link)], ""

    quantity = max(1, int(getattr(order, "quantity", 1) or 1))
    names = _config_names(order.id, quantity)
    base = names[0] if names else ""
    created: list[tuple[str, str]] = []
    prefix = f"falcon_{order.user_id}_"
    budget = max(1, 32 - len(prefix))
    for index in range(quantity):
        if len(names) > 1:
            # برای هر کانفیگ نام مستقل کاربر
            suffix_base = names[index] if index < len(names) else ""
        else:
            suffix_base = base
            if base and quantity > 1 and index > 0:
                suffix_base = f"{base}{index + 1}"
        username = None
        result = None
        for attempt in range(5):
            if suffix_base:
                if attempt == 0:
                    suffix = suffix_base[:budget]
                else:
                    num = str(attempt + 1)
                    suffix = f"{suffix_base[: max(1, budget - len(num))]}{num}"
                username = f"{prefix}{suffix}"[:32]
            else:
                username = generate_marzban_username(order.user_id)
            result = client.create_user(
                username,
                plan["data_limit_gb"],
                plan["days"],
                data_limit_bytes=limit_bytes,
            )
            if result and client.get_user(username):
                break
            result = None
        # اگر نام سفارشی رد شد، با پسوند تصادفی کوتاه دوباره تلاش کن
        if not result:
            for _ in range(5):
                username = generate_marzban_username(order.user_id)
                result = client.create_user(
                    username,
                    plan["data_limit_gb"],
                    plan["days"],
                    data_limit_bytes=limit_bytes,
                )
                if result and client.get_user(username):
                    break
                result = None
        if not result or not username:
            continue
        link = direct_from_result(result, client, username) or ""
        created.append((username, link))
    if not created:
        return [], "ساخت کانفیگ در سرور ناموفق بود."
    return created, ""


def _fulfill_topup(order: Order) -> None:
    """شارژ کیف پول پس از پرداخت آنلاین سفارش افزایش موجودی."""
    from django.db.models import F

    from .views import _telegram_send

    amount = int(order.amount or 0)
    if amount <= 0:
        return
    BotUser.objects.filter(user_id=order.user_id).update(
        wallet_balance=F("wallet_balance") + amount
    )
    try:
        with connection.cursor() as cur:
            cur.execute(
                """
                INSERT INTO wallet_transactions (user_id, amount, kind, description)
                VALUES (%s, %s, 'topup', %s)
                """,
                [int(order.user_id), amount, f"افزایش موجودی — سفارش {order.id}"],
            )
    except Exception:
        logger.warning("ثبت تراکنش کیف پول سفارش %s ناموفق بود", order.id)
    _telegram_send(
        int(order.user_id),
        f"✅ <b>موجودی شما افزایش یافت</b>\n\n"
        f"💰 مبلغ: <b>{amount:,} تومان</b>\n"
        f"🆔 سفارش: <code>{order.id}</code>",
    )


def _fulfill_volume_topup(order: Order) -> tuple[bool, str]:
    """افزایش حجم روی همان کانفیگ پس از تایید سفارش (بدون ساخت کانفیگ تازه)."""
    from .views import _telegram_send, _telegram_send_config

    username = (getattr(order, "renew_username", None) or "").strip()
    gb = int(getattr(order, "extra_gb", 0) or 0)
    if not username or gb <= 0:
        return False, "این سفارش نام کانفیگ یا حجم معتبر ندارد."

    server = VpnServer.objects.filter(id=order.server_id).first() if order.server_id else None
    client = client_for(server)
    if not client.configured:
        return False, "تنظیمات Marzban در پنل کامل نیست."

    result = client.add_volume(username, gb)
    if not result:
        return False, f"افزایش حجم کانفیگ {username} در سرور ناموفق بود."

    link = direct_from_result(result, client, username) or ""
    from django.utils import timezone as _tz

    Order.objects.filter(id=order.id).update(status="paid", reviewed_at=_tz.now())
    Payment.objects.filter(order_id=order.id).update(status="paid")
    order.status = "paid"

    invoice = ""
    try:
        invoice = issue_invoice(order.id).number
    except Exception:
        logger.warning("صدور فاکتور سفارش %s ناموفق بود", order.id)

    total_gb = ""
    data_limit = int((result or {}).get("data_limit") or 0)
    if data_limit:
        total_gb = f"📊 حجم کل سرویس: <b>{data_limit / (1024 ** 3):.0f} گیگابایت</b>\n"
    invoice_line = f"🧾 شماره پیگیری: <code>{invoice}</code>\n" if invoice else ""
    text = (
        f"✅ <b>حجم سرویس شما افزایش یافت</b>\n\n"
        f"👤 کانفیگ: <code>{username}</code>\n"
        f"➕ حجم افزوده: <b>{gb} گیگابایت</b>\n"
        f"{total_gb}"
        f"{invoice_line}\n"
        "مصرف قبلی ریست نشد و حجم جدید روی همان کانفیگ اعمال شد."
    )
    if link:
        text += f"\n\n🔗 <b>لینک اتصال</b>\n<code>{link}</code>"
        _telegram_send_config(int(order.user_id), text, link, qr_label="کانفیگ")
    else:
        _telegram_send(int(order.user_id), text)
    return True, ""


def _links_for_paid(order: Order) -> dict:
    user = BotUser.objects.filter(user_id=order.user_id).first()
    username = (user.marzban_username if user else "") or ""
    link = ""
    if username:
        server = VpnServer.objects.filter(id=order.server_id).first() if order.server_id else None
        client = client_for(server)
        if client.configured:
            link = direct_from_result(None, client, username) or ""
    invoice = ""
    try:
        invoice = issue_invoice(order.id).number
    except Exception:
        logger.warning("خواندن فاکتور سفارش %s ناموفق بود", order.id)
    return {
        "ok": True,
        "already": True,
        "username": username,
        "direct_link": link,
        "invoice": invoice,
    }


def _notify_user(order: Order, plan: dict, created: list[tuple[str, str]], invoice: str) -> None:
    from .plan_volume import format_plan_volume
    from .views import _telegram_send, _telegram_send_config

    reward = apply_referral_reward(order.id)
    if reward:
        _telegram_send(
            int(reward["referrer_id"]),
            f"🎁 <b>پاداش دعوت واریز شد</b>\n\n"
            f"یک نفر با کد دعوت شما خرید کرد.\n"
            f"سهم شما: <b>{reward['percent']}٪</b> = "
            f"<b>{reward['amount']:,} تومان</b>\n"
            f"این مبلغ به کیف پولتان اضافه شد و فقط برای خرید VPN "
            f"داخل ربات قابل استفاده است (قابل برداشت نیست).",
        )
    if not created:
        return
    if len(created) == 1:
        username, link = created[0]
        if link:
            text = link_message(
                plan["name"],
                plan["data_limit_gb"],
                plan["days"],
                username,
                link,
                invoice,
                volume_label=format_plan_volume(plan),
            )
            _telegram_send_config(order.user_id, text, link)
            return
    # چند کانفیگ: هر کانفیگ جداگانه با QR اختصاصی خودش ارسال می‌شود
    for index, (username, link) in enumerate(created, start=1):
        label = f"کانفیگ {index} — {username}"
        if link:
            text = (
                f"🔗 <b>{label}</b>\n\n"
                f"👤 نام کاربری: <code>{username}</code>\n"
                f"<code>{link}</code>"
            )
            _telegram_send_config(order.user_id, text, link, qr_label=label)
        else:
            _telegram_send(
                order.user_id,
                f"🔗 <b>{label}</b>\n\n"
                f"👤 نام کاربری: <code>{username}</code>\n"
                "⚠️ لینک این کانفیگ از سرور دریافت نشد؛ با پشتیبانی تماس بگیرید.",
            )
    summary = (
        f"✅ <b>سرویس‌های شما فعال شد!</b>\n\n"
        f"📦 پلن: <b>{plan['name']}</b>\n"
        f"📊 حجم هر کانفیگ: <b>{format_plan_volume(plan)}</b>\n"
        f"📅 مدت: <b>{plan['days']} روز</b>\n"
        f"👥 تعداد: <b>{len(created)}</b>\n"
        f"🧾 شماره پیگیری: <code>{invoice}</code>\n\n"
        f"برای مدیریت و راهنمای اتصال، از «🔗 سرویس های من» استفاده کنید."
    )
    _telegram_send(order.user_id, summary)


def fulfill_order(order: Order, ref_id: str, wc_order_id: int | None) -> tuple[int, dict]:
    """همان مسیر تایید کارت‌به‌کارت: سفارش پرداخت‌شده، کانفیگ تازه، پیام تلگرام."""
    kind = (getattr(order, "kind", "service") or "service")

    if kind == "volume_topup":
        # سفارش افزایش حجم پلن ندارد؛ اول منقفل و بعد روی همان کانفیگ اعمال می‌شود
        with transaction.atomic():
            locked = Order.objects.select_for_update().filter(id=order.id).first()
            if not locked:
                return 404, {"ok": False, "error": "سفارش پیدا نشد."}
            if locked.status == "paid":
                return 200, {
                    "ok": True,
                    "already": True,
                    "username": (locked.renew_username or "").strip(),
                    "direct_link": "",
                    "invoice": "",
                }
            if locked.status in {"cancelled", "failed"}:
                return 409, {"ok": False, "error": "این سفارش لغو شده و قابل فعال‌سازی نیست."}
            ok, err = _fulfill_volume_topup(locked)
            if not ok:
                return 502, {"ok": False, "error": err}
        return 200, {
            "ok": True,
            "already": False,
            "username": (order.renew_username or "").strip(),
            "direct_link": "",
            "invoice": "",
        }

    plan = Plan.get_dict(order.plan_name)
    if not plan:
        return 500, {"ok": False, "error": "پلن این سفارش در ربات پیدا نشد."}

    with transaction.atomic():
        locked = Order.objects.select_for_update().filter(id=order.id).first()
        if not locked:
            return 404, {"ok": False, "error": "سفارش پیدا نشد."}
        if locked.status == "paid":
            payload = _links_for_paid(locked)
            return 200, payload
        if locked.status in {"cancelled", "failed"}:
            return 409, {"ok": False, "error": "این سفارش لغو شده و قابل فعال‌سازی نیست."}

        if (getattr(locked, "kind", "service") or "service") == "topup":
            _fulfill_topup(locked)
            locked.status = "paid"
            locked.payment_method = "online"
            locked.reviewed_at = timezone.now()
            locked.save()
            Payment.objects.filter(order_id=locked.id, payment_type="finopal").update(status="paid")
            return 200, {
                "ok": True,
                "already": False,
                "username": "",
                "direct_link": "",
                "invoice": "",
            }

        created, err = _create_vpns(locked, plan)
        if not created:
            return 502, {"ok": False, "error": err}
        username = created[-1][0]
        link = created[-1][1]

        note = (locked.admin_note or "").strip()
        extra = f"finopal:{ref_id or '-'}"
        if wc_order_id:
            extra += f" wc:{wc_order_id}"
        locked.admin_note = (note + "\n" + extra).strip() if note else extra
        locked.status = "paid"
        locked.payment_method = "online"
        locked.reviewed_at = timezone.now()
        locked.save()
        Payment.objects.filter(order_id=locked.id, payment_type="finopal").update(status="paid")
        BotUser.objects.filter(user_id=locked.user_id).update(marzban_username=username)

    invoice = ""
    try:
        invoice = issue_invoice(locked.id).number
    except Exception:
        logger.warning("صدور فاکتور سفارش %s ناموفق بود", locked.id)
    try:
        _notify_user(locked, plan, created, invoice)
    except Exception:
        logger.exception("اطلاع‌رسانی سفارش %s ناموفق بود", locked.id)
    return 200, {
        "ok": True,
        "already": False,
        "username": username,
        "direct_link": link or "",
        "invoice": invoice,
    }


def session_for_token(token: str) -> tuple[int, dict]:
    if not re.fullmatch(r"[A-Za-z0-9_-]{16,128}", token or ""):
        return 404, {"ok": False, "error": "لینک پرداخت نامعتبر است."}
    payment = (
        Payment.objects.filter(payment_type="finopal", reference_id=token).order_by("-id").first()
    )
    if not payment:
        return 404, {"ok": False, "error": "این لینک پرداخت پیدا نشد."}
    order = Order.objects.filter(id=payment.order_id).first()
    if not order:
        return 404, {"ok": False, "error": "سفارش پیدا نشد."}

    created = _as_aware(payment.created_at)
    if (
        order.status not in {"paid"}
        and created
        and timezone.now() - created > timedelta(hours=SESSION_HOURS)
    ):
        return 410, {"ok": False, "error": "مهلت این لینک پرداخت تمام شده. از ربات دوباره پرداخت را بزنید."}

    plan_row = Plan.objects.filter(id=order.plan_name).first()
    user = BotUser.objects.filter(user_id=order.user_id).first()
    name = ""
    if user:
        name = user.first_name or user.username or ""
    kind = (getattr(order, "kind", "service") or "service")
    if kind == "volume_topup":
        gb = int(getattr(order, "extra_gb", 0) or 0)
        plan_name = f"افزایش حجم {gb} گیگابایت"
        emoji = "➕"
    elif kind == "topup":
        plan_name = "افزایش موجودی کیف پول"
        emoji = "💰"
    else:
        plan_name = plan_row.name if plan_row else order.plan_name
        emoji = (plan_row.emoji if plan_row else "") or ""
    return 200, {
        "ok": True,
        "order_id": order.id,
        "user_id": int(order.user_id),
        "plan_id": order.plan_name,
        "plan_name": plan_name,
        "emoji": emoji,
        "amount_toman": int(order.amount or 0),
        "status": order.status,
        "customer_name": name,
    }


def mark_token_paid(token: str, ref_id: str, wc_order_id: int, amount_toman: int, amount_rial: int) -> tuple[int, dict]:
    if not re.fullmatch(r"[A-Za-z0-9_-]{16,128}", token or ""):
        return 404, {"ok": False, "error": "توکن نامعتبر است."}
    payment = (
        Payment.objects.filter(payment_type="finopal", reference_id=token).order_by("-id").first()
    )
    if not payment:
        return 404, {"ok": False, "error": "پرداخت پیدا نشد."}
    order = Order.objects.filter(id=payment.order_id).first()
    if not order:
        return 404, {"ok": False, "error": "سفارش پیدا نشد."}
    expected = int(order.amount or 0)
    toman_ok = amount_toman > 0 and abs(amount_toman - expected) <= 1
    rial_ok = amount_rial > 0 and abs(amount_rial - expected * 10) <= 10
    if order.status != "paid" and not (toman_ok or rial_ok):
        return 409, {"ok": False, "error": "مبلغ پرداخت با سفارش ربات یکی نیست."}
    return fulfill_order(order, ref_id, wc_order_id)


def register_shop_sale(
    *,
    plan_id: str,
    telegram_id: int,
    amount_toman: int,
    wc_order_id: int,
    ref_id: str,
    customer_name: str,
) -> tuple[int, dict]:
    plan_row = Plan.objects.filter(id=plan_id).first()
    if not plan_row:
        return 404, {"ok": False, "error": "این پلن در ربات ثبت نشده است."}
    if amount_toman <= 0:
        return 400, {"ok": False, "error": "مبلغ نامعتبر است."}
    if telegram_id <= 0:
        return 400, {"ok": False, "error": "آیدی تلگرام نامعتبر است."}

    reference = f"wc:{int(wc_order_id)}"
    existing = Payment.objects.filter(payment_type="finopal", reference_id=reference).order_by("-id").first()
    if existing:
        order = Order.objects.filter(id=existing.order_id).first()
        if not order:
            return 404, {"ok": False, "error": "سفارش فروشگاه در ربات پیدا نشد."}
        return fulfill_order(order, ref_id, wc_order_id)

    user = BotUser.objects.filter(user_id=telegram_id).first()
    if user and user.is_banned:
        return 403, {"ok": False, "error": "این کاربر در ربات مسدود است."}
    if not user:
        BotUser.objects.create(
            user_id=telegram_id,
            first_name=(customer_name or "")[:128],
            created_at=timezone.now(),
            wallet_balance=0,
            is_admin=False,
            is_banned=False,
        )
    order = Order.objects.create(
        user_id=telegram_id,
        plan_name=plan_id,
        amount=int(amount_toman),
        payment_method="online",
        status="pending",
        created_at=timezone.now(),
    )
    Payment.objects.create(
        order_id=order.id,
        payment_type="finopal",
        reference_id=reference,
        status="pending",
        created_at=timezone.now(),
    )
    return fulfill_order(order, ref_id, wc_order_id)
