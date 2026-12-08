"""صفحه‌های عملیاتی پنل: اشتراک، تیکت، تخفیف، نماینده، سرور، امنیت."""
from __future__ import annotations

import io
from datetime import datetime, timedelta

import qrcode
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.models import Group, User
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .access import is_manager, manager_required
from .marzban import generate_marzban_username, pick_direct_link
from .models import (
    AuditLog,
    BotSetting,
    BotUser,
    DiscountCode,
    HealthBeat,
    Order,
    Payment,
    Plan,
    Refund,
    Reseller,
    ResellerPrice,
    Ticket,
    TicketMessage,
    UserNote,
    UserTag,
    VpnServer,
)
from .jalali import format_jalali, jalali_month_start
from .services import (
    client_for,
    direct_from_result,
    ensure_panel_defaults,
    issue_invoice,
    link_message,
    log_action,
    resolve_order_configs,
)
from .plan_volume import format_plan_volume, plan_data_limit_bytes
from .views import _base_ctx, _telegram_send, _telegram_send_config, staff_required

TAGS = ("vip", "problem", "reseller")


def _page(active: str, title: str, extra: dict | None = None) -> dict:
    ctx = _base_ctx(active)
    ctx["title"] = title
    if extra:
        ctx.update(extra)
    return ctx


@staff_required
def user_qr(request, user_id: int):
    user = get_object_or_404(BotUser, user_id=user_id)
    client = client_for()
    data = client.get_user(user.marzban_username or "")
    link = pick_direct_link(data or {}) or "falcon"
    image = qrcode.make(link)
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return HttpResponse(buf.getvalue(), content_type="image/png")


@staff_required
@require_POST
def user_resend(request, user_id: int):
    user = get_object_or_404(BotUser, user_id=user_id)
    client = client_for()
    data = client.get_user(user.marzban_username or "")
    link = pick_direct_link(data or {})
    if not link:
        messages.error(request, "لینک اتصال پیدا نشد.")
        return redirect("panel:user_detail", user_id=user_id)
    _telegram_send_config(
        user_id,
        link_message("اشتراک فعلی", "—", "—", user.marzban_username, link),
        link,
    )
    log_action(request.user.get_username(), "resend_link", str(user_id))
    messages.success(request, "لینک و QR برای کاربر ارسال شد.")
    return redirect("panel:user_detail", user_id=user_id)


@staff_required
@require_POST
def user_extend(request, user_id: int):
    user = get_object_or_404(BotUser, user_id=user_id)
    days = int(request.POST.get("days") or 0)
    gb = int(request.POST.get("gb") or 0)
    client = client_for()
    if not client.extend_user(user.marzban_username or "", days, gb):
        messages.error(request, "تمدید در Marzban ناموفق بود.")
    else:
        log_action(request.user.get_username(), "extend", str(user_id), f"{days}d {gb}gb")
        messages.success(request, "اشتراک همان کاربر تمدید شد.")
    return redirect("panel:user_detail", user_id=user_id)


@staff_required
@require_POST
def user_status(request, user_id: int):
    user = get_object_or_404(BotUser, user_id=user_id)
    status = "disabled" if request.POST.get("status") == "disabled" else "active"
    client = client_for()
    if client.set_status(user.marzban_username or "", status):
        log_action(request.user.get_username(), "vpn_status", str(user_id), status)
        messages.success(request, "وضعیت VPN عوض شد.")
    else:
        messages.error(request, "تغییر وضعیت ناموفق بود.")
    return redirect("panel:user_detail", user_id=user_id)


@staff_required
@require_POST
def user_reset(request, user_id: int):
    user = get_object_or_404(BotUser, user_id=user_id)
    client = client_for()
    if client.reset_traffic(user.marzban_username or ""):
        log_action(request.user.get_username(), "reset_traffic", str(user_id))
        messages.success(request, "مصرف ریست شد.")
    else:
        messages.error(request, "ریست مصرف ناموفق بود.")
    return redirect("panel:user_detail", user_id=user_id)


@staff_required
@require_POST
def user_message(request, user_id: int):
    text = (request.POST.get("text") or "").strip()
    if text and _telegram_send(
        user_id,
        text,
        kind="direct",
        actor=request.user.get_username(),
    ):
        log_action(request.user.get_username(), "direct_message", str(user_id), text[:200])
        messages.success(request, "پیام ارسال شد.")
    else:
        messages.error(request, "پیام ارسال نشد.")
    return redirect("panel:user_detail", user_id=user_id)


@staff_required
@require_POST
def user_referral_percent(request, user_id: int):
    from django.db import connection

    from .referral import ensure_referral_schema

    ensure_referral_schema()
    raw = (request.POST.get("referral_percent") or "").strip()
    if raw == "":
        value = None
    else:
        try:
            value = max(0, min(100, int(raw)))
        except ValueError:
            messages.error(request, "درصد نامعتبر است.")
            return redirect("panel:user_detail", user_id=user_id)
    with connection.cursor() as cur:
        cur.execute(
            "UPDATE users SET referral_percent = ? WHERE user_id = ?",
            [value, user_id],
        )
    log_action(request.user.get_username(), "referral_percent", str(user_id), str(value))
    messages.success(
        request,
        "درصد دعوت این کاربر ذخیره شد." if value is not None else "درصد اختصاصی حذف شد؛ درصد عمومی اعمال می‌شود.",
    )
    return redirect("panel:user_detail", user_id=user_id)


@staff_required
@require_POST
def user_wallet_adjust(request, user_id: int):
    """کم یا زیاد کردن موجودی کیف پول کاربر + پیام تلگرام."""
    from django.db import connection

    from .referral import ensure_referral_schema

    ensure_referral_schema()
    raw = (request.POST.get("amount") or "").strip()
    action = (request.POST.get("action") or "add").strip().lower()
    note = (request.POST.get("note") or "").strip()
    try:
        amount = int(raw)
    except ValueError:
        amount = 0
    if amount <= 0:
        messages.error(request, "مبلغ باید عدد بزرگ‌تر از صفر باشد.")
        return redirect("panel:user_detail", user_id=user_id)
    if action not in {"add", "sub"}:
        messages.error(request, "عملیات نامعتبر است.")
        return redirect("panel:user_detail", user_id=user_id)

    with connection.cursor() as cur:
        cur.execute(
            "SELECT COALESCE(wallet_balance, 0) FROM users WHERE user_id = ?",
            [user_id],
        )
        row = cur.fetchone()
        if not row:
            messages.error(request, "کاربر پیدا نشد.")
            return redirect("panel:users")
        old_balance = int(row[0] or 0)
        if action == "add":
            new_balance = old_balance + amount
            delta = amount
        else:
            if amount > old_balance:
                messages.error(
                    request,
                    f"موجودی کافی نیست (موجودی فعلی: {old_balance:,} تومان).",
                )
                return redirect("panel:user_detail", user_id=user_id)
            new_balance = old_balance - amount
            delta = -amount
        cur.execute(
            "UPDATE users SET wallet_balance = ? WHERE user_id = ?",
            [new_balance, user_id],
        )

    log_action(
        request.user.get_username(),
        "wallet_adjust",
        str(user_id),
        f"{old_balance}->{new_balance} ({delta:+d}) {note}".strip(),
    )

    if delta > 0:
        msg = (
            "💰 <b>موجودی کیف پول افزایش یافت</b>\n\n"
            f"از طرف ادمین مبلغ <b>{amount:,} تومان</b> به کیف پول شما اضافه شد.\n"
            f"موجودی قبلی: <b>{old_balance:,} تومان</b>\n"
            f"موجودی فعلی: <b>{new_balance:,} تومان</b>\n"
        )
        verb = "افزایش"
    else:
        msg = (
            "💰 <b>موجودی کیف پول کاهش یافت</b>\n\n"
            f"از طرف ادمین مبلغ <b>{amount:,} تومان</b> از کیف پول شما کم شد.\n"
            f"موجودی قبلی: <b>{old_balance:,} تومان</b>\n"
            f"موجودی فعلی: <b>{new_balance:,} تومان</b>\n"
        )
        verb = "کاهش"
    if note:
        msg += f"\nتوضیح: {note}\n"
    msg += "\nاین موجودی فقط برای خرید VPN داخل ربات قابل استفاده است."

    if _telegram_send(user_id, msg):
        messages.success(request, f"موجودی {verb} یافت و به کاربر پیام ارسال شد. موجودی فعلی: {new_balance:,} تومان")
    else:
        messages.warning(
            request,
            f"موجودی {verb} یافت ({new_balance:,} تومان) ولی پیام تلگرام ارسال نشد.",
        )
    return redirect("panel:user_detail", user_id=user_id)


@staff_required
@require_POST
def user_note(request, user_id: int):
    body = (request.POST.get("body") or "").strip()
    if body:
        UserNote.objects.create(user_id=user_id, admin_name=request.user.get_username(), body=body)
        log_action(request.user.get_username(), "user_note", str(user_id))
    return redirect("panel:user_detail", user_id=user_id)


@staff_required
@require_POST
def user_tag(request, user_id: int):
    tag = (request.POST.get("tag") or "").strip()
    if tag in TAGS:
        if request.POST.get("remove") == "1":
            UserTag.objects.filter(user_id=user_id, tag=tag).delete()
        else:
            UserTag.objects.get_or_create(user_id=user_id, tag=tag)
        log_action(request.user.get_username(), "user_tag", str(user_id), tag)
    return redirect("panel:user_detail", user_id=user_id)


@manager_required
@require_POST
def user_gift(request, user_id: int):
    plan = Plan.get_dict(request.POST.get("plan_id") or "")
    if not plan:
        messages.error(request, "پلن نامعتبر است.")
        return redirect("panel:user_detail", user_id=user_id)
    client = client_for()
    username = generate_marzban_username(user_id)
    result = client.create_user(
        username,
        plan["data_limit_gb"],
        plan["days"],
        data_limit_bytes=plan_data_limit_bytes(plan),
    )
    link = direct_from_result(result, client, username)
    if not link:
        messages.error(request, "ساخت اشتراک هدیه ناموفق بود.")
        return redirect("panel:user_detail", user_id=user_id)
    BotUser.objects.filter(user_id=user_id).update(marzban_username=username)
    _telegram_send_config(
        user_id,
        link_message(
            plan["name"],
            plan["data_limit_gb"],
            plan["days"],
            username,
            link,
            volume_label=format_plan_volume(plan),
        ),
        link,
    )
    log_action(request.user.get_username(), "gift", str(user_id), username)
    messages.success(request, "اشتراک هدیه ساخته و ارسال شد.")
    return redirect("panel:user_detail", user_id=user_id)


@staff_required
@require_POST
def order_refund(request, order_id: int):
    if not is_manager(request.user):
        messages.error(request, "ثبت بازگشت وجه فقط برای مدیر است.")
        return redirect("panel:order_detail", order_id=order_id)
    from django.db import connection, transaction

    from .referral import credit_wallet, ensure_referral_schema

    order = get_object_or_404(Order, id=order_id)
    try:
        amount = int(request.POST.get("amount") or order.amount or 0)
    except (TypeError, ValueError):
        amount = 0
    if amount <= 0:
        messages.error(request, "مبلغ بازگشت باید بزرگ‌تر از صفر باشد.")
        return redirect("panel:order_detail", order_id=order_id)
    reason = (request.POST.get("reason") or "").strip()
    user_id = int(order.user_id)

    ensure_referral_schema()
    with connection.cursor() as cur:
        cur.execute(
            "SELECT COALESCE(wallet_balance, 0) FROM users WHERE user_id = ?",
            [user_id],
        )
        row = cur.fetchone()
    if not row:
        messages.error(request, "کاربر سفارش پیدا نشد؛ بازگشت وجه ثبت نشد.")
        return redirect("panel:order_detail", order_id=order_id)
    old_balance = int(row[0] or 0)

    try:
        with transaction.atomic():
            credit_wallet(user_id, amount)
            with connection.cursor() as cur:
                cur.execute(
                    "SELECT COALESCE(wallet_balance, 0) FROM users WHERE user_id = ?",
                    [user_id],
                )
                new_row = cur.fetchone()
                new_balance = int((new_row[0] if new_row else old_balance) or 0)
            if new_balance != old_balance + amount:
                updated = BotUser.objects.filter(user_id=user_id).update(
                    wallet_balance=old_balance + amount
                )
                if not updated:
                    raise RuntimeError("wallet credit failed")
                new_balance = old_balance + amount

            Refund.objects.create(
                order_id=order.id,
                amount=amount,
                reason=reason or "بازگشت به کیف پول",
                admin_name=request.user.get_username(),
            )
            order.refunded = True
            order.save(update_fields=["refunded"])
    except Exception:
        messages.error(request, "اعتبار کیف پول ثبت نشد؛ دوباره تلاش کنید.")
        return redirect("panel:order_detail", order_id=order_id)

    if request.POST.get("disable_vpn") == "1":
        bot_user = BotUser.objects.filter(user_id=user_id).first()
        if bot_user and bot_user.marzban_username:
            try:
                client_for().set_status(bot_user.marzban_username, "disabled")
            except Exception:
                pass

    note_line = f"\n📝 {reason}" if reason else ""
    _telegram_send(
        user_id,
        f"💸 بازگشت وجه سفارش <b>#{order.id}</b>\n"
        f"مبلغ <b>{amount:,}</b> تومان به کیف پول شما برگشت.\n"
        f"موجودی جدید: <b>{new_balance:,}</b> تومان.{note_line}",
    )
    log_action(
        request.user.get_username(),
        "refund",
        str(order.id),
        f"amount={amount}; wallet={old_balance}->{new_balance}; {reason}",
    )
    messages.success(
        request,
        f"بازگشت وجه ثبت شد و {amount:,} تومان به کیف پول کاربر اضافه شد (موجودی: {new_balance:,}).",
    )
    return redirect("panel:order_detail", order_id=order_id)


@staff_required
@require_POST
def order_resend(request, order_id: int):
    order = get_object_or_404(Order, id=order_id)
    server = (
        VpnServer.objects.filter(id=order.server_id).first()
        if getattr(order, "server_id", None)
        else None
    )
    client = client_for(server)
    invoice = issue_invoice(order.id)
    plan = Plan.get_dict(order.plan_name) or {
        "id": order.plan_name,
        "name": order.plan_name,
        "data_limit_gb": "—",
        "days": "—",
    }

    # همهٔ کانفیگ‌های سفارش (با واریانت‌های retry ساخت) را دوباره بفرست
    entries = resolve_order_configs(order, client) if client.configured else []

    sent = 0
    for entry in entries:
        username = entry.get("username") or ""
        if not username:
            continue
        link = pick_direct_link(entry.get("data") or {})
        if not link:
            continue
        _telegram_send_config(
            order.user_id,
            link_message(
                plan["name"],
                plan["data_limit_gb"],
                plan["days"],
                username,
                link,
                invoice.number,
                volume_label=format_plan_volume(plan),
            ),
            link,
            qr_label=f"کانفیگ {username}",
        )
        sent += 1

    if not sent:
        messages.error(request, "لینک از Marzban خوانده نشد.")
        return redirect("panel:order_detail", order_id=order_id)
    log_action(request.user.get_username(), "resend_order", str(order.id))
    messages.success(request, f"لینک، فاکتور و QR برای {sent} کانفیگ ارسال شد.")
    return redirect("panel:order_detail", order_id=order_id)


@staff_required
def tickets_list(request):
    status = (request.GET.get("status") or "open").strip()
    qs = Ticket.objects.all()
    if status in {"open", "answered", "closed"}:
        qs = qs.filter(status=status)
    counts = {
        "open": Ticket.objects.filter(status="open").count(),
        "answered": Ticket.objects.filter(status="answered").count(),
        "closed": Ticket.objects.filter(status="closed").count(),
    }
    return render(
        request,
        "panel/tickets.html",
        _page("tickets", "تیکت‌ها", {"tickets": qs[:200], "status": status, "counts": counts}),
    )


@staff_required
def ticket_detail(request, ticket_id: int):
    ticket = get_object_or_404(Ticket, id=ticket_id)
    return render(
        request,
        "panel/ticket_detail.html",
        _page("tickets", f"تیکت #{ticket.id}", {"ticket": ticket, "ticket_messages": ticket.messages.all()}),
    )


@staff_required
@require_POST
def ticket_mark_answered(request, ticket_id: int):
    ticket = get_object_or_404(Ticket, id=ticket_id)
    ticket.status = "answered"
    ticket.save(update_fields=["status", "updated_at"])
    log_action(request.user.get_username(), "ticket_answered", str(ticket.id))
    messages.success(request, f"تیکت #{ticket.id} به پاسخ‌داده‌شده منتقل شد.")
    return redirect("panel:tickets")


@staff_required
@require_POST
def ticket_reply(request, ticket_id: int):
    ticket = get_object_or_404(Ticket, id=ticket_id)
    body = (request.POST.get("body") or "").strip()
    if body:
        TicketMessage.objects.create(ticket=ticket, sender="admin", admin_name=request.user.get_username(), body=body)
        if request.POST.get("close") == "1":
            ticket.status = "closed"
            note = "پاسخ ارسال شد و تیکت بسته شد."
        else:
            ticket.status = "answered"
            note = "پاسخ ارسال شد و تیکت رفت به پاسخ‌داده‌شده."
        ticket.save(update_fields=["status", "updated_at"])
        _telegram_send(
            ticket.user_id,
            f"💬 پاسخ پشتیبانی:\n{body}",
            kind="ticket",
            actor=request.user.get_username(),
        )
        log_action(request.user.get_username(), "ticket_reply", str(ticket.id))
        messages.success(request, note)
    return redirect("panel:ticket_detail", ticket_id=ticket.id)


@manager_required
def discounts(request):
    if request.method == "POST":
        DiscountCode.objects.create(
            code=(request.POST.get("code") or "").strip().upper(),
            kind=request.POST.get("kind") or "percent",
            amount=int(request.POST.get("amount") or 0),
            max_uses=int(request.POST.get("max_uses") or 0),
            note=(request.POST.get("note") or "").strip(),
            active=True,
        )
        log_action(request.user.get_username(), "discount_create", request.POST.get("code") or "")
        messages.success(request, "کد تخفیف ساخته شد.")
        return redirect("panel:discounts")
    return render(request, "panel/discounts.html", _page("discounts", "کد تخفیف", {"codes": DiscountCode.objects.all()}))


@manager_required
@require_POST
def discount_toggle(request, code_id: int):
    row = get_object_or_404(DiscountCode, id=code_id)
    row.active = not row.active
    row.save(update_fields=["active"])
    return redirect("panel:discounts")


def _server_form_payload(request) -> dict:
    return {
        "name": (request.POST.get("name") or "").strip(),
        "location": (request.POST.get("location") or "").strip(),
        "api_url": (request.POST.get("api_url") or "").strip(),
        "username": (request.POST.get("username") or "").strip(),
        "password": (request.POST.get("password") or "").strip(),
        "inbound_tag": (request.POST.get("inbound_tag") or "VLESS_REALITY_443").strip(),
        "is_default": request.POST.get("is_default") == "1",
        "is_active": request.POST.get("is_active") == "1",
    }


@manager_required
def servers(request):
    ensure_panel_defaults()
    edit_id = request.GET.get("edit")
    editing = None
    if edit_id and str(edit_id).isdigit():
        editing = VpnServer.objects.filter(id=int(edit_id)).first()

    if request.method == "POST":
        payload = _server_form_payload(request)
        edit_server_id = (request.POST.get("server_id") or "").strip()
        if edit_server_id.isdigit():
            row = get_object_or_404(VpnServer, id=int(edit_server_id))
            if not payload["password"]:
                payload["password"] = row.password
            for key, value in payload.items():
                setattr(row, key, value)
            row.save()
            if row.is_default:
                VpnServer.objects.exclude(id=row.id).update(is_default=False)
                row.is_active = True
                row.save(update_fields=["is_active"])
            log_action(request.user.get_username(), "server_update", row.name)
            messages.success(request, "سرور به‌روز شد.")
            return redirect("panel:servers")

        if not payload["password"]:
            messages.error(request, "رمز پنل مرزبان الزامی است.")
            return redirect("panel:servers")
        row = VpnServer.objects.create(
            name=payload["name"],
            location=payload["location"],
            api_url=payload["api_url"],
            username=payload["username"],
            password=payload["password"],
            inbound_tag=payload["inbound_tag"],
            is_default=payload["is_default"],
            is_active=True,
        )
        if row.is_default:
            VpnServer.objects.exclude(id=row.id).update(is_default=False)
        log_action(request.user.get_username(), "server_create", row.name)
        messages.success(request, "سرور اضافه شد. اگر بیش از یک سرور فعال باشد، ربات لوکیشن را می‌پرسد.")
        return redirect("panel:servers")

    return render(
        request,
        "panel/servers.html",
        _page("servers", "سرورها", {"servers": VpnServer.objects.all(), "editing": editing}),
    )


@manager_required
@require_POST
def server_default(request, server_id: int):
    VpnServer.objects.update(is_default=False)
    VpnServer.objects.filter(id=server_id).update(is_default=True, is_active=True)
    log_action(request.user.get_username(), "server_default", str(server_id))
    return redirect("panel:servers")


@manager_required
@require_POST
def server_toggle(request, server_id: int):
    row = get_object_or_404(VpnServer, id=server_id)
    if row.is_default and row.is_active:
        messages.error(request, "سرور پیش‌فرض را نمی‌توان خاموش کرد. اول سرور دیگری را پیش‌فرض کنید.")
        return redirect("panel:servers")
    row.is_active = not row.is_active
    if not row.is_active:
        row.is_default = False
    row.save(update_fields=["is_active", "is_default"])
    log_action(request.user.get_username(), "server_toggle", f"{row.name}:{int(row.is_active)}")
    return redirect("panel:servers")


@manager_required
@require_POST
def server_delete(request, server_id: int):
    row = get_object_or_404(VpnServer, id=server_id)
    if row.is_default:
        messages.error(request, "سرور پیش‌فرض را حذف نکنید. اول سرور دیگری را پیش‌فرض کنید.")
        return redirect("panel:servers")
    name = row.name
    row.delete()
    log_action(request.user.get_username(), "server_delete", name)
    messages.success(request, "سرور حذف شد.")
    return redirect("panel:servers")


def _resolve_telegram_user_id(raw: str) -> int | None:
    """آیدی عددی یا یوزرنیم تلگرام (@name / name) را به user_id تبدیل می‌کند."""
    text = (raw or "").strip().lstrip("@")
    if not text:
        return None
    if text.isdigit():
        return int(text)
    user = BotUser.objects.filter(username__iexact=text).first()
    return int(user.user_id) if user else None


@manager_required
def resellers(request):
    if request.method == "POST":
        user_id = _resolve_telegram_user_id(request.POST.get("user_id") or "")
        if not user_id:
            messages.error(
                request,
                "آیدی تلگرام نامعتبر است. عدد آیدی یا یوزرنیم ثبت‌شده در ربات را وارد کنید (مثلاً 123456 یا ashkan_k81).",
            )
            return redirect("panel:resellers")
        Reseller.objects.update_or_create(
            user_id=user_id,
            defaults={
                "name": (request.POST.get("name") or str(user_id)).strip(),
                "balance": int(request.POST.get("balance") or 0),
                "active": True,
            },
        )
        UserTag.objects.get_or_create(user_id=user_id, tag="reseller")
        log_action(request.user.get_username(), "reseller_save", str(user_id))
        messages.success(request, "نماینده ذخیره شد.")
        return redirect("panel:resellers")
    return render(
        request,
        "panel/resellers.html",
        _page("resellers", "نمایندگان", {"resellers": Reseller.objects.all(), "plans": Plan.objects.all()}),
    )


@manager_required
@require_POST
def reseller_price(request, reseller_id: int):
    reseller = get_object_or_404(Reseller, id=reseller_id)
    ResellerPrice.objects.update_or_create(
        reseller=reseller,
        plan_id=(request.POST.get("plan_id") or "").strip(),
        defaults={"price": int(request.POST.get("price") or 0)},
    )
    return redirect("panel:resellers")


@manager_required
@require_POST
def reseller_balance(request, reseller_id: int):
    reseller = get_object_or_404(Reseller, id=reseller_id)
    reseller.balance = int(request.POST.get("balance") or 0)
    reseller.active = request.POST.get("active") == "1"
    reseller.save(update_fields=["balance", "active"])
    log_action(request.user.get_username(), "reseller_balance", str(reseller.user_id), str(reseller.balance))
    return redirect("panel:resellers")


@manager_required
def staff_list(request):
    if request.method == "POST":
        username = (request.POST.get("username") or "").strip()
        password = request.POST.get("password") or ""
        role = request.POST.get("role") or "support"
        if username and password:
            user, _ = User.objects.get_or_create(username=username, defaults={"is_staff": True})
            user.is_staff = True
            user.set_password(password)
            user.save()
            user.groups.clear()
            group, _ = Group.objects.get_or_create(name=role if role in {"support", "manager"} else "support")
            user.groups.add(group)
            log_action(request.user.get_username(), "staff_save", username, role)
            messages.success(request, "همکار ذخیره شد.")
        return redirect("panel:staff")
    return render(
        request,
        "panel/staff.html",
        _page("staff", "مدیران", {"staff": User.objects.filter(is_staff=True)}),
    )


@staff_required
def password_change(request):
    form = PasswordChangeForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        log_action(request.user.get_username(), "password_change", request.user.get_username())
        messages.success(request, "رمز پنل عوض شد.")
        return redirect("panel:dashboard")
    return render(request, "panel/password.html", _page("password", "تغییر رمز", {"form": form}))


@manager_required
def audit_list(request):
    from django.core.paginator import Paginator

    from .labels import ACTION_LABELS, SUBJECT_TYPE_LABELS

    qs = AuditLog.objects.all()
    q = (request.GET.get("q") or "").strip()
    action = (request.GET.get("action") or "").strip()
    subject_type = (request.GET.get("type") or "").strip()
    admin_name = (request.GET.get("admin") or "").strip()
    if q:
        qs = qs.filter(
            Q(admin_name__icontains=q)
            | Q(action__icontains=q)
            | Q(action_display__icontains=q)
            | Q(target__icontains=q)
            | Q(detail__icontains=q)
            | Q(subject_description__icontains=q)
            | Q(ip_address__icontains=q)
        )
    if action:
        qs = qs.filter(action=action)
    if subject_type:
        qs = qs.filter(subject_type=subject_type)
    if admin_name:
        qs = qs.filter(admin_name=admin_name)

    page_obj = Paginator(qs, 40).get_page(request.GET.get("page"))
    admins = (
        AuditLog.objects.exclude(admin_name="")
        .values_list("admin_name", flat=True)
        .distinct()
        .order_by("admin_name")
    )
    used_actions = (
        AuditLog.objects.exclude(action="")
        .values_list("action", flat=True)
        .distinct()
        .order_by("action")
    )
    return render(
        request,
        "panel/audit.html",
        _page(
            "audit",
            "گزارش فعالیت",
            {
                "page_obj": page_obj,
                "rows": page_obj,
                "q": q,
                "filter_action": action,
                "filter_type": subject_type,
                "filter_admin": admin_name,
                "admins": list(admins),
                "action_choices": [(a, ACTION_LABELS.get(a, a)) for a in used_actions],
                "type_choices": [
                    (k, v)
                    for k, v in SUBJECT_TYPE_LABELS.items()
                    if AuditLog.objects.filter(subject_type=k).exists()
                ]
                or list(SUBJECT_TYPE_LABELS.items()),
            },
        ),
    )


@manager_required
def audit_detail(request, log_id: int):
    row = get_object_or_404(AuditLog, id=log_id)
    return render(request, "panel/audit_detail.html", _page("audit", "جزئیات فعالیت", {"row": row}))


@csrf_exempt
def zarinpal_callback(request):
    authority = (request.GET.get("Authority") or "").strip()
    status = (request.GET.get("Status") or "").strip()
    payment = Payment.objects.filter(reference_id=authority).order_by("-id").first()
    if not payment or status != "OK":
        return HttpResponse("پرداخت انجام نشد. به ربات برگردید.", status=400)
    order = Order.objects.filter(id=payment.order_id).first()
    if not order:
        return HttpResponse("سفارش پیدا نشد.", status=404)
    if order.status == "paid":
        return HttpResponse("این سفارش قبلاً فعال شده است.")
    merchant = BotSetting.get("zarinpal_merchant", "")
    if not merchant:
        return HttpResponse("مرچنت زرین‌پال در تنظیمات پنل خالی است.", status=500)
    import requests

    verify = requests.post(
        "https://api.zarinpal.com/pg/v4/payment/verify.json",
        json={"merchant_id": merchant, "authority": authority, "amount": int(order.amount) * 10},
        timeout=20,
    ).json()
    if verify.get("data", {}).get("code") not in (100, 101):
        return HttpResponse("تایید زرین‌پال ناموفق بود.", status=400)
    plan = Plan.get_dict(order.plan_name)
    if not plan:
        return HttpResponse("پلن پیدا نشد.", status=500)

    from .referral import apply_referral_reward, credit_wallet, try_debit_wallet

    amount = int(order.amount or 0)
    # ۱) شارژ کیف پول ۲) کسر برای خرید
    credit_wallet(order.user_id, amount)
    if not try_debit_wallet(order.user_id, amount):
        return HttpResponse(
            "پرداخت تایید شد ولی کسر از کیف پول ناموفق بود. با پشتیبانی تماس بگیرید.",
            status=500,
        )

    server = VpnServer.objects.filter(id=order.server_id).first() if order.server_id else None
    client = client_for(server)
    username = generate_marzban_username(order.user_id)
    result = client.create_user(
        username,
        plan["data_limit_gb"],
        plan["days"],
        data_limit_bytes=plan_data_limit_bytes(plan),
    )
    link = direct_from_result(result, client, username)
    if not link:
        # مبلغ قبلاً از کیف کم شده؛ برگردان
        credit_wallet(order.user_id, amount)
        return HttpResponse("پرداخت تایید شد ولی ساخت VPN ناموفق بود. مبلغ در کیف پول شماست.", status=500)
    BotUser.objects.filter(user_id=order.user_id).update(marzban_username=username)
    order.status = "paid"
    order.payment_method = "online_wallet"
    order.reviewed_at = datetime.now()
    order.save(update_fields=["status", "reviewed_at", "payment_method"])
    payment.status = "paid"
    payment.save(update_fields=["status"])
    invoice = issue_invoice(order.id)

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
    _telegram_send_config(
        order.user_id,
        "✅ پرداخت آنلاین موفق بود.\n"
        f"مبلغ {amount:,} تومان به کیف پول واریز و برای این سفارش از کیف پول کسر شد.\n\n"
        + link_message(
            plan["name"],
            plan["data_limit_gb"],
            plan["days"],
            username,
            link,
            invoice.number,
            volume_label=format_plan_volume(plan),
        ),
        link,
    )
    log_action("zarinpal", "auto_paid", str(order.id), username)
    return HttpResponse("پرداخت موفق بود. لینک اتصال در تلگرام ارسال شد.")


def revenue_series(days: int = 14) -> list[dict]:
    today = datetime.now().date()
    start = today - timedelta(days=days - 1)
    paid = Order.objects.filter(status="paid", refunded=False)
    totals = {}
    for order in paid:
        if not order.created_at:
            continue
        day = order.created_at.date() if hasattr(order.created_at, "date") else None
        if day and day >= start:
            totals[day] = totals.get(day, 0) + int(order.amount or 0)
    peak = max(totals.values(), default=1) or 1
    series = []
    for offset in range(days):
        day = start + timedelta(days=offset)
        amount = totals.get(day, 0)
        series.append(
            {
                "label": format_jalali(day, "day", isolate=False),
                "amount": amount,
                "width": int(amount * 100 / peak),
            }
        )
    return series


def dashboard_extra() -> dict:
    today = datetime.now().date()
    month_start = jalali_month_start(today)
    week_ago = today - timedelta(days=7)
    paid = Order.objects.filter(status="paid", refunded=False)
    month = 0
    week_orders = 0
    for order in paid:
        day = order.created_at.date() if order.created_at and hasattr(order.created_at, "date") else None
        if day and day >= month_start:
            month += int(order.amount or 0)
        if day and day >= week_ago:
            week_orders += 1

    status_counts = {
        "paid": Order.objects.filter(status="paid").count(),
        "pending": Order.objects.filter(status__in=["pending", "awaiting_review"]).count(),
        "failed": Order.objects.filter(status="failed").count(),
        "cancelled": Order.objects.filter(status="cancelled").count(),
    }
    status_peak = max(status_counts.values() or [1]) or 1
    status_chart = [
        {"key": "paid", "label": "پرداخت‌شده", "count": status_counts["paid"], "width": int(status_counts["paid"] * 100 / status_peak), "tone": "success"},
        {"key": "pending", "label": "در انتظار", "count": status_counts["pending"], "width": int(status_counts["pending"] * 100 / status_peak), "tone": "warning"},
        {"key": "failed", "label": "رد شده", "count": status_counts["failed"], "width": int(status_counts["failed"] * 100 / status_peak), "tone": "danger"},
        {"key": "cancelled", "label": "لغو شده", "count": status_counts["cancelled"], "width": int(status_counts["cancelled"] * 100 / status_peak), "tone": "muted"},
    ]

    plan_totals: dict[str, int] = {}
    for order in paid:
        name = order.plan_display or order.plan_name or "نامشخص"
        plan_totals[name] = plan_totals.get(name, 0) + 1
    top_plans = sorted(plan_totals.items(), key=lambda x: x[1], reverse=True)[:5]
    plan_peak = max((c for _, c in top_plans), default=1) or 1
    plan_chart = [
        {"label": name, "count": count, "width": int(count * 100 / plan_peak)}
        for name, count in top_plans
    ]

    return {
        "revenue_month": month,
        "chart": revenue_series(14),
        "orders_week": week_orders,
        "status_chart": status_chart,
        "plan_chart": plan_chart,
        "avg_ticket": int(month / max(1, sum(1 for o in paid if o.created_at and hasattr(o.created_at, "date") and o.created_at.date() >= month_start))) if month else 0,
        "health": list(HealthBeat.objects.all()),
        "open_tickets": Ticket.objects.filter(status="open").count(),
        "new_users_week": BotUser.objects.filter(created_at__date__gte=week_ago).count(),
    }
