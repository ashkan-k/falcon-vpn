"""ویوهای پیشرفته پنل ادمین"""
from __future__ import annotations

import html
import json
import logging
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.views import LoginView
from django.core.paginator import Paginator
from django.db.models import Count, Q, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .access import manager_required
from .acquisition import user_source
from .models import (
    AccountingSkip,
    BotSetting,
    BotUser,
    Invoice,
    Order,
    OutboundMessageBatch,
    OutboundMessageLog,
    Payment,
    PaymentCard,
    Plan,
    Refund,
    UserNote,
    UserTag,
    VpnServer,
)
from .outbound import create_batch, finish_batch, telegram_send
from .payment_cards import format_card_number, migrate_legacy_single_card, normalize_card_number
from .marzban import generate_marzban_username, pick_direct_link
from .services import (
    client_for,
    issue_invoice,
    link_message,
    log_action,
    resolve_order_configs,
)
from .plan_defaults import (
    DEFAULT_SETTINGS,
    SETTING_KEYS,
    seed_default_plans,
    seed_default_settings,
)
from .labels import resolve_order_pay_method
from .referral import apply_referral_reward

logger = logging.getLogger(__name__)


def _attach_order_pay_methods(orders) -> None:
    """برای هر سفارش، روش پرداخت قابل‌نمایش را از payments/رسید استخراج می‌کند."""
    order_list = list(orders)
    if not order_list:
        return
    ids = [o.id for o in order_list]
    pays = Payment.objects.filter(order_id__in=ids).order_by("-id")
    by_order: dict[int, list[str]] = {}
    for p in pays:
        by_order.setdefault(p.order_id, []).append(p.payment_type or "")
    for order in order_list:
        method = resolve_order_pay_method(
            order.payment_method,
            payment_types=by_order.get(order.id),
            has_receipt=bool(order.receipt_file),
        )
        order.display_pay_method = method
        # همگام‌سازی دیتابیس برای سفارش‌های قدیمی که pending مانده‌اند
        current = (order.payment_method or "").strip().lower()
        if method != "pending" and current in {"", "pending"} and method != current:
            Order.objects.filter(id=order.id).update(payment_method=method)
            order.payment_method = method



def staff_required(view):
    return login_required(user_passes_test(lambda u: u.is_staff)(view))


class PanelLoginView(LoginView):
    template_name = "panel/login.html"
    redirect_authenticated_user = True

    def get_success_url(self):
        return self.get_redirect_url() or reverse("panel:dashboard")

    def form_valid(self, form):
        response = super().form_valid(form)
        log_action(self.request.user.get_username(), "login", self.request.user.get_username())
        return response


# نام‌های درخواستی برای urls.py
login_view = PanelLoginView.as_view()


def panel_logout(request):
    if request.user.is_authenticated:
        log_action(request.user.get_username(), "logout", request.user.get_username())
    logout(request)
    return redirect("panel:login")


def _pending_count() -> int:
    return Order.objects.filter(status__in=["pending", "awaiting_review"]).count()


def _receipt_count() -> int:
    return (
        Order.objects.filter(status="awaiting_review")
        .exclude(receipt_file__isnull=True)
        .exclude(receipt_file="")
        .count()
    )


def _base_ctx(active: str) -> dict:
    return {
        "active_menu": active,
        "pending_count": _pending_count(),
        "receipt_count": _receipt_count(),
    }


def _telegram_send(
    chat_id: int,
    text: str,
    *,
    kind: str = "direct",
    actor: str = "",
    batch=None,
) -> bool:
    """ارسال پیام تلگرام + ثبت لاگ تحویل."""
    return telegram_send(
        int(chat_id),
        text,
        kind=kind,
        actor=actor,
        batch=batch,
    )


def _notify_admins_order_reviewed(order: Order, actor: str, action_fa: str) -> None:
    """به بقیه ادمین‌های تلگرام اطلاع می‌دهد سفارش از صف بررسی خارج شد."""
    ids = list(getattr(settings, "NOTIFY_IDS", []) or [])
    if not ids:
        return
    text = (
        f"🔔 <b>سفارش #{order.id} {action_fa}</b>\n\n"
        f"👤 ادمین پنل: <b>{actor}</b>\n"
        f"👥 کاربر: <code>{order.user_id}</code>\n"
        f"📦 مورد: {order.plan_display}\n\n"
        "این سفارش از صف بررسی خارج شد؛ نیازی به اقدام دوباره نیست."
    )
    for admin_id in ids:
        _telegram_send(int(admin_id), text, kind="system", actor=actor or "panel")


def _telegram_send_photo(chat_id: int, photo_bytes: bytes, caption: str = "") -> bool:
    token = settings.BOT_TOKEN
    if not token or not photo_bytes:
        return False
    try:
        import uuid

        boundary = f"----FalconBoundary{uuid.uuid4().hex}"
        parts: list[bytes] = []

        def add_field(name: str, value: str) -> None:
            parts.append(
                (
                    f"--{boundary}\r\n"
                    f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
                    f"{value}\r\n"
                ).encode("utf-8")
            )

        add_field("chat_id", str(int(chat_id)))
        if caption:
            add_field("caption", caption[:1024])
            add_field("parse_mode", "HTML")
        parts.append(
            (
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="photo"; filename="falcon-config-qr.png"\r\n'
                f"Content-Type: image/png\r\n\r\n"
            ).encode("utf-8")
        )
        parts.append(photo_bytes)
        parts.append(f"\r\n--{boundary}--\r\n".encode("utf-8"))
        body = b"".join(parts)
        req = urllib.request.Request(
            f"https://api.telegram.org/bot{token}/sendPhoto",
            data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status == 200
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return False


def _telegram_send_config(
    chat_id: int,
    text: str,
    direct_link: str | None = None,
    qr_label: str | None = None,
) -> None:
    # ابتدا QR کد، سپس متن کانفیگ (ترتیب درخواستی)
    if direct_link:
        try:
            from .services import make_config_qr_png

            png = make_config_qr_png(direct_link)
            caption = (
                f"📱 <b>QR کد {qr_label}</b>\nبا اسکنر برنامه VPN اسکن کنید."
                if qr_label
                else "📱 <b>QR کد کانفیگ</b>\nبا اسکنر برنامه VPN اسکن کنید."
            )
            _telegram_send_photo(chat_id, png, caption=caption)
        except Exception:
            pass
    _telegram_send(chat_id, text)


@staff_required
def dashboard(request):
    seed_default_settings()
    today = timezone.now().date()
    week_ago = today - timedelta(days=7)

    order_stats = Order.objects.aggregate(
        total=Count("id"),
        paid=Count("id", filter=Q(status="paid")),
        pending=Count("id", filter=Q(status__in=["pending", "awaiting_review"])),
        unpaid=Count("id", filter=Q(status__in=["pending", "awaiting_review"])),
        cancelled=Count("id", filter=Q(status="cancelled")),
        failed=Count("id", filter=Q(status="failed")),
        with_receipt=Count(
            "id",
            filter=Q(status="awaiting_review")
            & ~Q(receipt_file__isnull=True)
            & ~Q(receipt_file=""),
        ),
        revenue=Sum("amount", filter=Q(status="paid")),
        revenue_today=Sum(
            "amount", filter=Q(status="paid", created_at__date=today)
        ),
        revenue_week=Sum(
            "amount", filter=Q(status="paid", created_at__date__gte=week_ago)
        ),
        orders_today=Count("id", filter=Q(created_at__date=today)),
    )

    ctx = _base_ctx("dashboard")
    ctx.update(
        {
            "stats": {
                "orders_total": order_stats["total"] or 0,
                "paid": order_stats["paid"] or 0,
                "pending": order_stats["pending"] or 0,
                "unpaid": order_stats["unpaid"] or 0,
                "failed": order_stats["failed"] or 0,
                "cancelled": order_stats["cancelled"] or 0,
                "with_receipt": order_stats["with_receipt"] or 0,
                "revenue": int(order_stats["revenue"] or 0),
                "revenue_today": int(order_stats["revenue_today"] or 0),
                "revenue_week": int(order_stats["revenue_week"] or 0),
                "orders_today": order_stats["orders_today"] or 0,
                "users_total": BotUser.objects.count(),
                "users_active": BotUser.objects.filter(
                    marzban_username__isnull=False, is_banned=False
                )
                .exclude(marzban_username="")
                .count(),
                "users_banned": BotUser.objects.filter(is_banned=True).count(),
                "users_today": BotUser.objects.filter(created_at__date=today).count(),
                "payments_total": Payment.objects.count(),
            },
            "recent_orders": Order.objects.all()[:10],
            "pending_receipts": Order.objects.filter(status="awaiting_review")
            .exclude(receipt_file__isnull=True)
            .exclude(receipt_file="")[:6],
        }
    )
    try:
        from .ops_views import dashboard_extra

        ctx.update(dashboard_extra())
    except Exception:
        ctx.update({"revenue_month": 0, "chart": [], "health": [], "open_tickets": 0})
    return render(request, "panel/dashboard.html", ctx)


# نام درخواستی برای urls.py
dashboard_view = dashboard


@staff_required
def users_list(request):
    q = (request.GET.get("q") or "").strip()
    filter_ban = (request.GET.get("ban") or "").strip()
    filter_active = (request.GET.get("active") or "").strip()
    wallet = (request.GET.get("wallet") or "").strip()

    qs = BotUser.objects.all()
    if q:
        filters = (
            Q(username__icontains=q)
            | Q(first_name__icontains=q)
            | Q(marzban_username__icontains=q)
        )
        if q.isdigit():
            filters = filters | Q(user_id=int(q))
        qs = qs.filter(filters)
    if filter_ban == "1":
        qs = qs.filter(is_banned=True)
    elif filter_ban == "0":
        qs = qs.filter(is_banned=False)
    if filter_active == "1":
        qs = qs.filter(marzban_username__isnull=False).exclude(marzban_username="")
    elif filter_active == "0":
        qs = qs.filter(Q(marzban_username__isnull=True) | Q(marzban_username=""))
    if wallet == "1":
        qs = qs.filter(wallet_balance__gt=0)
    elif wallet == "0":
        qs = qs.filter(Q(wallet_balance__isnull=True) | Q(wallet_balance=0))

    page_obj = Paginator(qs, 20).get_page(request.GET.get("page"))
    ctx = _base_ctx("users")
    ctx.update(
        {
            "page_obj": page_obj,
            "q": q,
            "filter_ban": filter_ban,
            "filter_active": filter_active,
            "filter_wallet": wallet,
            "list_stats": {
                "total": BotUser.objects.count(),
                "active": BotUser.objects.filter(marzban_username__isnull=False, is_banned=False)
                .exclude(marzban_username="")
                .count(),
                "banned": BotUser.objects.filter(is_banned=True).count(),
                "wallet": BotUser.objects.filter(wallet_balance__gt=0).count(),
                "filtered": qs.count(),
            },
        }
    )
    return render(request, "panel/users.html", ctx)


@staff_required
def user_create(request):
    ctx = _base_ctx("users")
    if request.method == "POST":
        try:
            user_id = int((request.POST.get("user_id") or "").strip())
        except ValueError:
            messages.error(request, "آیدی تلگرام باید عدد باشد.")
            return render(request, "panel/user_form.html", {**ctx, "mode": "create"})
        if BotUser.objects.filter(user_id=user_id).exists():
            messages.error(request, "این آیدی قبلاً ثبت شده است.")
            return render(request, "panel/user_form.html", {**ctx, "mode": "create", "form": request.POST})
        BotUser.objects.create(
            user_id=user_id,
            username=(request.POST.get("username") or "").strip() or None,
            first_name=(request.POST.get("first_name") or "").strip() or None,
            marzban_username=(request.POST.get("marzban_username") or "").strip() or None,
            wallet_balance=int(request.POST.get("wallet_balance") or 0),
            is_banned=request.POST.get("is_banned") == "1",
            created_at=timezone.now(),
        )
        log_action(request.user.get_username(), "user_create", str(user_id))
        messages.success(request, f"کاربر {user_id} ساخته شد.")
        return redirect("panel:user_detail", user_id=user_id)
    return render(request, "panel/user_form.html", {**ctx, "mode": "create"})


@staff_required
def user_edit(request, user_id: int):
    user = get_object_or_404(BotUser, user_id=user_id)
    ctx = _base_ctx("users")
    if request.method == "POST":
        user.username = (request.POST.get("username") or "").strip() or None
        user.first_name = (request.POST.get("first_name") or "").strip() or None
        user.marzban_username = (request.POST.get("marzban_username") or "").strip() or None
        try:
            user.wallet_balance = int(request.POST.get("wallet_balance") or 0)
        except ValueError:
            user.wallet_balance = 0
        user.is_banned = request.POST.get("is_banned") == "1"
        user.save(
            update_fields=["username", "first_name", "marzban_username", "wallet_balance", "is_banned"]
        )
        log_action(request.user.get_username(), "user_edit", str(user_id))
        messages.success(request, "اطلاعات کاربر ذخیره شد.")
        return redirect("panel:user_detail", user_id=user_id)
    return render(request, "panel/user_form.html", {**ctx, "mode": "edit", "bot_user": user})


@staff_required
@require_POST
def user_delete(request, user_id: int):
    user = get_object_or_404(BotUser, user_id=user_id)
    UserNote.objects.filter(user_id=user_id).delete()
    UserTag.objects.filter(user_id=user_id).delete()
    user.delete()
    log_action(request.user.get_username(), "user_delete", str(user_id))
    messages.success(request, f"کاربر {user_id} حذف شد.")
    return redirect("panel:users")


@staff_required
def user_detail(request, user_id: int):
    user = get_object_or_404(BotUser, user_id=user_id)
    orders = Order.objects.filter(user_id=user_id)
    paid_qs = orders.filter(status="paid")
    paid_sum = paid_qs.aggregate(s=Sum("amount"))["s"] or 0
    live = None
    if user.marzban_username:
        data = client_for().get_user(user.marzban_username) or {}
        used = int(data.get("used_traffic") or 0)
        limit = int(data.get("data_limit") or 0)
        expire = data.get("expire")
        from .jalali import format_jalali_html

        expire_dt = (
            datetime.fromtimestamp(int(expire), tz=timezone.utc) if expire else None
        )
        live = {
            "status": data.get("status") or "—",
            "online": bool(data.get("online_at")),
            "used_gb": round(used / (1024 ** 3), 2),
            "limit_gb": round(limit / (1024 ** 3), 2) if limit else None,
            "percent": int(used * 100 / limit) if limit else 0,
            "expire": expire_dt,
            "expire_html": format_jalali_html(expire_dt, sqlite_local=False)
            if expire_dt
            else "—",
        }
    ctx = _base_ctx("users")
    ctx.update(
        {
            "bot_user": user,
            "orders": orders[:50],
            "stats": {
                "orders": orders.count(),
                "paid": paid_qs.count(),
                "spent": int(paid_sum),
            },
            "live": live,
            "acquisition": user_source(user_id),
            "notes": UserNote.objects.filter(user_id=user_id)[:20],
            "tags": list(UserTag.objects.filter(user_id=user_id).values_list("tag", flat=True)),
            "plans": Plan.objects.filter(is_active=True),
        }
    )
    return render(request, "panel/user_detail.html", ctx)


@staff_required
@require_POST
def user_ban(request, user_id: int):
    user = get_object_or_404(BotUser, user_id=user_id)
    user.is_banned = True
    user.save(update_fields=["is_banned"])
    log_action(request.user.get_username(), "ban", str(user_id))
    _telegram_send(
        user_id,
        "⛔ حساب شما در ربات Falcon VPN مسدود شد. برای پیگیری با پشتیبانی تماس بگیرید.",
    )
    messages.success(request, f"کاربر {user_id} مسدود شد.")
    next_url = request.POST.get("next") or ""
    if next_url.startswith("/"):
        return redirect(next_url)
    return redirect("panel:user_detail", user_id=user_id)


@staff_required
@require_POST
def user_unban(request, user_id: int):
    user = get_object_or_404(BotUser, user_id=user_id)
    user.is_banned = False
    user.save(update_fields=["is_banned"])
    log_action(request.user.get_username(), "unban", str(user_id))
    _telegram_send(user_id, "✅ مسدودی حساب شما در Falcon VPN رفع شد.")
    messages.success(request, f"مسدودی کاربر {user_id} رفع شد.")

    next_url = request.POST.get("next") or ""
    if next_url.startswith("/"):
        return redirect(next_url)
    return redirect("panel:user_detail", user_id=user_id)


@staff_required
def orders_list(request):
    q = (request.GET.get("q") or "").strip()
    status = (request.GET.get("status") or "").strip()
    tab = (request.GET.get("tab") or "all").strip()
    has_receipt = (request.GET.get("receipt") or "").strip()

    qs = Order.objects.all()

    if tab == "paid":
        qs = qs.filter(status="paid")
    elif tab == "unpaid":
        qs = qs.filter(status__in=["pending", "awaiting_review"])
    elif tab == "review":
        qs = qs.filter(status="awaiting_review")
    elif tab == "rejected":
        qs = qs.filter(status="failed")
    elif tab == "cancelled":
        qs = qs.filter(status="cancelled")
    elif tab == "failed":
        qs = qs.filter(status__in=["failed", "cancelled"])
    elif status:
        qs = qs.filter(status=status)

    if q:
        import re as _re

        filters = Q(plan_name__icontains=q) | Q(config_name__icontains=q)
        if q.isdigit():
            filters = filters | Q(id=int(q)) | Q(user_id=int(q))
        # شماره پیگیری FV-000163 → سفارش #163 و جستجو در جدول فاکتور
        fv = _re.fullmatch(r"(?i)FV-0*(\d+)", q.strip())
        if fv:
            filters = filters | Q(id=int(fv.group(1)))
        invoice_ids = list(
            Invoice.objects.filter(number__icontains=q).values_list("order_id", flat=True)[:100]
        )
        if invoice_ids:
            filters = filters | Q(id__in=invoice_ids)
        qs = qs.filter(filters)

    if has_receipt == "1":
        qs = qs.exclude(receipt_file__isnull=True).exclude(receipt_file="")
    elif has_receipt == "0":
        qs = qs.filter(Q(receipt_file__isnull=True) | Q(receipt_file=""))

    counts = {
        "all": Order.objects.count(),
        "paid": Order.objects.filter(status="paid").count(),
        "unpaid": Order.objects.filter(
            status__in=["pending", "awaiting_review"]
        ).count(),
        "review": Order.objects.filter(status="awaiting_review").count(),
        "rejected": Order.objects.filter(status="failed").count(),
        "cancelled": Order.objects.filter(status="cancelled").count(),
        "failed": Order.objects.filter(
            status__in=["failed", "cancelled"]
        ).count(),
    }

    page_obj = Paginator(qs, 20).get_page(request.GET.get("page"))
    # object_list ممکن است queryset باشد؛ باید list ثابت شود تا display_pay_method نپرد
    orders = list(page_obj.object_list)
    _attach_order_pay_methods(orders)
    skipped = set(
        AccountingSkip.objects.filter(order_id__in=[order.id for order in orders]).values_list(
            "order_id", flat=True
        )
    )
    for order in orders:
        order.skip_accounting = order.id in skipped
    page_obj.object_list = orders
    ctx = _base_ctx("orders")
    ctx.update(
        {
            "page_obj": page_obj,
            "q": q,
            "status": status,
            "tab": tab,
            "has_receipt": has_receipt,
            "status_choices": Order.STATUS_CHOICES,
            "counts": counts,
            "list_stats": {
                "total": counts["all"],
                "paid": counts["paid"],
                "pending": counts["unpaid"],
                "review": counts["review"],
                "filtered": qs.count(),
                "revenue": int(
                    Order.objects.filter(status="paid").aggregate(s=Sum("amount"))["s"] or 0
                ),
            },
        }
    )
    return render(request, "panel/orders.html", ctx)


@staff_required
def orders_export(request):
    """خروجی CSV فارسی سفارش‌ها (قابل باز شدن در اکسل) با تاریخ شمسی LTR."""
    from .jalali import format_jalali
    from .labels import payment_method_label, status_label

    tab = (request.GET.get("tab") or "all").strip()
    qs = Order.objects.all().order_by("-id")
    if tab == "paid":
        qs = qs.filter(status="paid")
    elif tab == "unpaid":
        qs = qs.filter(status__in=["pending", "awaiting_review"])
    elif tab == "review":
        qs = qs.filter(status="awaiting_review")
    elif tab == "failed":
        qs = qs.filter(status__in=["failed", "cancelled"])

    orders = list(qs[:5000])
    _attach_order_pay_methods(orders)
    user_ids = {o.user_id for o in orders}
    users = {
        u.user_id: u
        for u in BotUser.objects.filter(user_id__in=user_ids)
    }
    plan_names = {p.id: p.name for p in Plan.objects.all()}

    def csv_cell(value) -> str:
        text = "" if value is None else str(value)
        text = text.replace("\r\n", " ").replace("\n", " ").replace("\r", " ")
        if any(ch in text for ch in (',', '"', '\n')):
            return '"' + text.replace('"', '""') + '"'
        return text

    headers = [
        "شماره سفارش",
        "آیدی تلگرام",
        "نام کاربر",
        "یوزرنیم تلگرام",
        "پلن",
        "شناسه پلن",
        "مبلغ (تومان)",
        "روش پرداخت",
        "وضعیت",
        "نام کانفیگ",
        "تمدید کانفیگ",
        "سرور",
        "رسید",
        "یادداشت رسید",
        "یادداشت ادمین",
        "تاریخ ثبت (شمسی)",
        "ساعت ثبت",
        "تاریخ بررسی (شمسی)",
    ]
    lines = [",".join(headers)]
    for o in orders:
        user = users.get(o.user_id)
        created_j = (
            format_jalali(o.created_at, "datetime", isolate=False, western_digits=True)
            if o.created_at
            else ""
        )
        created_date = ""
        created_time = ""
        if created_j and " " in created_j:
            created_date, created_time = created_j.split(" ", 1)
        elif created_j:
            created_date = created_j
        reviewed_j = ""
        if o.reviewed_at:
            reviewed_j = format_jalali(
                o.reviewed_at, "datetime", isolate=False, western_digits=True
            )
        method = getattr(o, "display_pay_method", None) or o.payment_method or ""
        lines.append(
            ",".join(
                [
                    csv_cell(o.id),
                    csv_cell(o.user_id),
                    csv_cell((user.first_name if user else "") or ""),
                    csv_cell((user.username if user else "") or ""),
                    csv_cell(plan_names.get(o.plan_name) or o.plan_display or o.plan_name),
                    csv_cell(o.plan_name or ""),
                    csv_cell(o.amount),
                    csv_cell(payment_method_label(method)),
                    csv_cell(status_label(o.status or "")),
                    csv_cell(getattr(o, "config_name", None) or ""),
                    csv_cell(getattr(o, "renew_username", None) or ""),
                    csv_cell(o.server_id or ""),
                    csv_cell("بله" if o.receipt_file else "خیر"),
                    csv_cell(o.receipt_note or ""),
                    csv_cell(o.admin_note or ""),
                    csv_cell(f"\u200E{created_date}" if created_date else ""),
                    csv_cell(f"\u200E{created_time}" if created_time else ""),
                    csv_cell(f"\u200E{reviewed_j}" if reviewed_j else ""),
                ]
            )
        )

    # BOM برای باز شدن درست فارسی در Excel
    body = "\ufeff" + "\n".join(lines)
    resp = HttpResponse(body, content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="orders_{tab}.csv"'
    return resp


def _config_entry_display(entry: dict) -> dict:
    """ردیف آمادهٔ نمایش برای جدول کانفیگ‌های سفارش (وضعیت زندهٔ Marzban)."""
    import math
    from datetime import timezone as dt_timezone

    from .jalali import format_jalali
    from .labels import status_label

    data = entry.get("data") or {}
    used = int(data.get("used_traffic") or 0)
    limit = int(data.get("data_limit") or 0)
    used_gb = round(used / (1024**3), 2)
    limit_gb = round(limit / (1024**3), 2) if limit else 0
    from .jalali import format_jalali_html

    expire_ts = int(data.get("expire") or 0)
    expire_text = "—"
    days = None
    if expire_ts:
        try:
            expire_dt = datetime.fromtimestamp(expire_ts, tz=dt_timezone.utc)
            expire_text = format_jalali_html(expire_dt, sqlite_local=False)
            days = max(
                0,
                int(math.ceil((expire_ts - datetime.now().timestamp()) / 86400)),
            )
        except Exception:
            pass
    status = str(data.get("status") or "") if data else ""
    return {
        "slot": entry.get("slot") or "",
        "username": entry.get("username") or "",
        "found": bool(entry.get("username") and data),
        "status": status,
        "status_label": status_label(status) if status else "پیدا نشد",
        "used_gb": used_gb,
        "limit_gb": limit_gb,
        "unlimited": limit == 0,
        "expire_text": expire_text,
        "days": days,
    }


@staff_required
def order_detail(request, order_id: int):
    order = get_object_or_404(Order, id=order_id)
    bot_user = BotUser.objects.filter(user_id=order.user_id).first()
    payments = list(Payment.objects.filter(order_id=order_id))
    _attach_order_pay_methods([order])
    invoice = Invoice.objects.filter(order_id=order_id).first()
    if order.status == "paid" and invoice is None:
        invoice = issue_invoice(order.id)

    config_entries = []
    try:
        if (order.status or "") == "paid" and (
            max(1, int(order.quantity or 1)) > 1
            or order.config_names_list
            or (order.renew_username or "").strip()
        ):
            server = (
                VpnServer.objects.filter(id=order.server_id).first()
                if order.server_id
                else None
            )
            client = client_for(server)
            if client.configured:
                raw_entries = resolve_order_configs(order, client)
                config_entries = [_config_entry_display(e) for e in raw_entries]
    except Exception:
        logger.exception("خواندن وضعیت کانفیگ‌های سفارش %s ناموفق بود", order_id)

    ctx = _base_ctx("orders")
    ctx.update(
        {
            "order": order,
            "bot_user": bot_user,
            "payments": payments,
            "invoice": invoice,
            "refunds": Refund.objects.filter(order_id=order_id),
            "skip_accounting": AccountingSkip.objects.filter(order_id=order_id).exists(),
            "config_entries": config_entries,
        }
    )
    return render(request, "panel/order_detail.html", ctx)


@manager_required
@require_POST
def order_accounting_toggle(request, order_id: int):
    """سفارش را از درآمد حسابداری خارج یا دوباره وارد می‌کند. VPN و وضعیت سفارش عوض نمی‌شود."""
    order = get_object_or_404(Order, id=order_id)
    row = AccountingSkip.objects.filter(order_id=order.id).first()
    if row:
        row.delete()
        log_action(request.user.get_username(), "order_include_accounting", str(order.id), request=request)
        messages.success(request, f"سفارش #{order.id} دوباره وارد حسابداری شد.")
    else:
        AccountingSkip.objects.create(order_id=order.id, created_by=request.user.get_username())
        log_action(request.user.get_username(), "order_skip_accounting", str(order.id), request=request)
        messages.success(request, f"سفارش #{order.id} از حسابداری خارج شد.")
    next_url = request.POST.get("next") or ""
    if next_url.startswith("/"):
        return redirect(next_url)
    return redirect("panel:order_detail", order_id=order.id)


@staff_required
@require_POST
def order_mark_paid(request, order_id: int):
    order = get_object_or_404(Order, id=order_id)
    if order.status not in {"pending", "awaiting_review"}:
        messages.info(
            request,
            f"سفارش #{order_id} قبلاً بررسی شده است (وضعیت: {order.get_status_display()}). "
            "تایید دوباره انجام نشد.",
        )
        return redirect("panel:order_detail", order_id=order_id)
    note = (request.POST.get("admin_note") or "").strip()
    if note:
        order.admin_note = note

    if (getattr(order, "kind", "service") or "service") == "topup":
        from .wordpress_sync import _fulfill_topup

        _fulfill_topup(order)
        order.status = "paid"
        order.reviewed_at = timezone.now()
        order.save()
        Payment.objects.filter(order_id=order_id).update(status="paid")
        log_action(request.user.get_username(), "approve", str(order_id), "topup")
        messages.success(request, f"سفارش #{order_id} تایید و کیف پول کاربر شارژ شد.")
        _notify_admins_order_reviewed(
            order, request.user.get_username(), "تایید شد (شارژ کیف پول)"
        )
        next_url = request.POST.get("next") or ""
        if next_url.startswith("/"):
            return redirect(next_url)
        return redirect("panel:order_detail", order_id=order_id)

    if (getattr(order, "kind", "service") or "service") == "volume_topup":
        from .wordpress_sync import _fulfill_volume_topup

        ok, err = _fulfill_volume_topup(order)
        if not ok:
            messages.error(request, err or "افزایش حجم در Marzban ناموفق بود. سفارش تایید نشد.")
            return redirect("panel:order_detail", order_id=order_id)
        log_action(request.user.get_username(), "approve", str(order_id), "volume_topup")
        messages.success(request, f"سفارش #{order_id} تایید و حجم به کانفیگ کاربر اضافه شد.")
        _notify_admins_order_reviewed(
            order, request.user.get_username(), "تایید شد (افزایش حجم)"
        )
        next_url = request.POST.get("next") or ""
        if next_url.startswith("/"):
            return redirect(next_url)
        return redirect("panel:order_detail", order_id=order_id)

    plan = Plan.get_dict(order.plan_name)
    activate = request.POST.get("activate", "1") != "0"
    direct_link = None
    marzban_username = None
    created: list[tuple[str, str]] = []

    if activate and plan:
        from .wordpress_sync import _create_vpns

        created, err = _create_vpns(order, plan)
        if not created:
            messages.error(request, err or "ساخت کانفیگ در Marzban ناموفق بود. سفارش تایید نشد.")
            return redirect("panel:order_detail", order_id=order_id)
        marzban_username = created[-1][0]
        direct_link = next((link for _, link in created if link), None)

        bot_user = BotUser.objects.filter(user_id=order.user_id).first()
        if bot_user:
            bot_user.marzban_username = marzban_username
            update_fields = ["marzban_username"]
            from .plan_volume import is_trial_plan

            if is_trial_plan(plan):
                bot_user.trial_used = True
                update_fields.append("trial_used")
            bot_user.save(update_fields=update_fields)

    order.status = "paid"
    order.reviewed_at = timezone.now()
    pay_types = list(
        Payment.objects.filter(order_id=order_id).values_list("payment_type", flat=True)
    )
    method = resolve_order_pay_method(
        order.payment_method,
        payment_types=list(pay_types),
        has_receipt=bool(order.receipt_file),
    )
    if method and method != "pending":
        order.payment_method = method
    order.save()
    Payment.objects.filter(order_id=order_id).update(status="paid")

    invoice = issue_invoice(order.id)
    log_action(request.user.get_username(), "approve", str(order.id), marzban_username or "")
    if plan and created:
        from .wordpress_sync import _notify_user

        try:
            _notify_user(order, plan, created, invoice.number)
        except Exception:
            logger.exception("اطلاع‌رسانی سفارش %s ناموفق بود", order.id)
    else:
        _telegram_send(
            order.user_id,
            f"✅ سفارش <b>#{order.id}</b> ({order.plan_display}) تایید شد.\n"
            f"مبلغ: {order.amount:,} تومان",
        )

    messages.success(
        request,
        f"سفارش #{order_id} تایید شد"
        + (f" و اکانت {marzban_username} فعال شد." if marzban_username else "."),
    )
    _notify_admins_order_reviewed(order, request.user.get_username(), "تایید شد")
    next_url = request.POST.get("next") or ""
    if next_url.startswith("/"):
        return redirect(next_url)
    return redirect("panel:order_detail", order_id=order_id)


@staff_required
@require_POST
def order_reject(request, order_id: int):
    order = get_object_or_404(Order, id=order_id)
    if order.status not in {"pending", "awaiting_review"}:
        messages.info(
            request,
            f"سفارش #{order_id} قبلاً بررسی شده است (وضعیت: {order.get_status_display()}). "
            "رد دوباره انجام نشد.",
        )
        return redirect("panel:order_detail", order_id=order_id)
    order.status = "failed"
    order.reviewed_at = timezone.now()
    note = (request.POST.get("admin_note") or "").strip()
    if note:
        order.admin_note = note
    order.save()
    Payment.objects.filter(order_id=order_id).update(status="failed")
    reason = note or "رسید نامعتبر / اطلاعات ناقص"
    _telegram_send(
        order.user_id,
        f"❌ سفارش <b>#{order.id}</b> رد شد.\n"
        f"دلیل: {reason}\n"
        f"در صورت نیاز دوباره خرید کنید یا با پشتیبانی در تماس باشید.",
    )
    log_action(request.user.get_username(), "reject", str(order_id), reason)
    messages.warning(request, f"سفارش #{order_id} رد شد و به کاربر اطلاع داده شد.")
    _notify_admins_order_reviewed(order, request.user.get_username(), "رد شد")
    next_url = request.POST.get("next") or ""
    if next_url.startswith("/"):
        return redirect(next_url)
    return redirect("panel:order_detail", order_id=order_id)


@staff_required
@require_POST
def order_save_note(request, order_id: int):
    order = get_object_or_404(Order, id=order_id)
    order.admin_note = (request.POST.get("admin_note") or "").strip()
    order.save(update_fields=["admin_note"])
    messages.success(request, "یادداشت ذخیره شد.")
    return redirect("panel:order_detail", order_id=order_id)


@staff_required
@require_POST
def order_clear_receipt(request, order_id: int):
    order = get_object_or_404(Order, id=order_id)
    filename = order.receipt_file
    order.receipt_file = None
    order.receipt_note = None
    order.save(update_fields=["receipt_file", "receipt_note"])
    if filename:
        path = Path(settings.MEDIA_ROOT) / "receipts" / filename
        if path.is_file():
            try:
                path.unlink()
            except OSError:
                pass
    messages.success(request, "رسید پاک شد.")
    return redirect("panel:order_detail", order_id=order_id)


_DELETABLE_ORDER_STATUSES = frozenset({"pending", "awaiting_review", "cancelled", "failed"})


def _expire_order_vpn(order: Order) -> str:
    """کانفیگ مرتبط با سفارش را در Marzban خاموش/منقضی می‌کند."""
    bot_user = BotUser.objects.filter(user_id=order.user_id).first()
    username = (bot_user.marzban_username if bot_user else "") or ""
    if not username:
        return ""
    try:
        client = client_for()
        client.update_user(username, expire=int(datetime.now().timestamp()) - 60, status="disabled")
        return username
    except Exception:
        try:
            client_for().set_status(username, "disabled")
        except Exception:
            pass
        return username


@staff_required
@require_POST
def order_cancel(request, order_id: int):
    """لغو سفارش و منقضی کردن کانفیگ VPN کاربر."""
    order = get_object_or_404(Order, id=order_id)
    if order.status == "cancelled":
        messages.info(request, "این سفارش قبلاً لغو شده است.")
        return redirect("panel:order_detail", order_id=order_id)

    vpn_user = ""
    if order.status == "paid":
        vpn_user = _expire_order_vpn(order)

    order.status = "cancelled"
    order.reviewed_at = timezone.now()
    note = (request.POST.get("admin_note") or "").strip()
    if note:
        order.admin_note = note
    elif not order.admin_note:
        order.admin_note = "لغو توسط ادمین"
    order.save()
    Payment.objects.filter(order_id=order_id).update(status="failed")

    detail = f"vpn={vpn_user}" if vpn_user else "no-vpn"
    log_action(request.user.get_username(), "order_cancel", str(order_id), detail)
    vpn_line = "اشتراک VPN شما هم غیرفعال شد.\n" if vpn_user else ""
    _telegram_send(
        order.user_id,
        f"⛔️ سفارش <b>#{order.id}</b> لغو شد.\n{vpn_line}"
        "در صورت نیاز با پشتیبانی در تماس باشید.",
    )
    msg = f"سفارش #{order_id} لغو شد"
    if vpn_user:
        msg += f" و کانفیگ {vpn_user} منقضی شد."
    else:
        msg += "."
    messages.success(request, msg)
    next_url = request.POST.get("next") or ""
    if next_url.startswith("/"):
        return redirect(next_url)
    return redirect("panel:order_detail", order_id=order_id)


@staff_required
@require_POST
def order_delete(request, order_id: int):
    """حذف سفارش. برای سفارش پرداخت‌شده ابتدا کانفیگ منقضی می‌شود."""
    from django.db import connection

    order = get_object_or_404(Order, id=order_id)
    vpn_user = ""
    if order.status == "paid":
        vpn_user = _expire_order_vpn(order)
    elif order.status not in _DELETABLE_ORDER_STATUSES:
        messages.error(request, "این سفارش قابل حذف نیست.")
        return redirect("panel:order_detail", order_id=order_id)

    filename = order.receipt_file
    status_before = order.status
    Payment.objects.filter(order_id=order_id).delete()
    Invoice.objects.filter(order_id=order_id).delete()
    Refund.objects.filter(order_id=order_id).delete()
    with connection.cursor() as cur:
        try:
            cur.execute("DELETE FROM referral_rewards WHERE order_id = ?", [order_id])
        except Exception:
            pass
    order.delete()

    if filename:
        path = Path(settings.MEDIA_ROOT) / "receipts" / filename
        if path.is_file():
            try:
                path.unlink()
            except OSError:
                pass

    log_action(
        request.user.get_username(),
        "order_delete",
        str(order_id),
        f"{status_before}" + (f" vpn={vpn_user}" if vpn_user else ""),
    )
    messages.success(
        request,
        f"سفارش #{order_id} حذف شد"
        + (f" و کانفیگ {vpn_user} منقضی شد." if vpn_user else "."),
    )
    return redirect("panel:orders")


@staff_required
def receipts_list(request):
    scope = (request.GET.get("scope") or "pending").strip().lower()
    show_all = scope == "all"

    qs = Order.objects.exclude(receipt_file__isnull=True).exclude(receipt_file="")
    if not show_all:
        qs = qs.filter(status="awaiting_review")
    qs = qs.order_by("-created_at", "-id")

    page_obj = Paginator(qs, 12).get_page(request.GET.get("page"))
    ctx = _base_ctx("receipts")
    ctx["page_obj"] = page_obj
    ctx["scope"] = scope
    ctx["show_all"] = show_all
    ctx["total_all"] = Order.objects.exclude(receipt_file__isnull=True).exclude(
        receipt_file=""
    ).count()
    ctx["total_pending"] = Order.objects.filter(status="awaiting_review").exclude(
        receipt_file__isnull=True
    ).exclude(receipt_file="").count()
    return render(request, "panel/receipts.html", ctx)


@staff_required
def payments_list(request):
    ptype = (request.GET.get("type") or "").strip()
    pstatus = (request.GET.get("status") or "").strip()
    qs = Payment.objects.all()
    if ptype:
        qs = qs.filter(payment_type=ptype)
    if pstatus:
        qs = qs.filter(status=pstatus)

    counts = {
        "all": Payment.objects.count(),
        "pending": Payment.objects.filter(status="pending").count(),
        "paid": Payment.objects.filter(status="paid").count(),
        "failed": Payment.objects.filter(status="failed").count(),
    }
    q = (request.GET.get("q") or "").strip()
    if q:
        if q.isdigit():
            qs = qs.filter(Q(order_id=int(q)) | Q(id=int(q)) | Q(reference_id__icontains=q))
        else:
            qs = qs.filter(reference_id__icontains=q)

    page_obj = Paginator(qs, 20).get_page(request.GET.get("page"))
    order_ids = [p.order_id for p in page_obj]
    orders = {o.id: o for o in Order.objects.filter(id__in=order_ids)}
    rows = []
    for payment in page_obj:
        order = orders.get(payment.order_id)
        rows.append(
            {
                "payment": payment,
                "order": order,
                "amount": order.amount if order else None,
                "user_id": order.user_id if order else None,
                "receipt_file": order.receipt_file if order else None,
            }
        )
    ctx = _base_ctx("payments")
    ctx.update(
        {
            "page_obj": page_obj,
            "rows": rows,
            "ptype": ptype,
            "pstatus": pstatus,
            "q": q,
            "counts": counts,
        }
    )
    return render(request, "panel/payments.html", ctx)


@manager_required
def broadcast(request):
    ctx = _base_ctx("broadcast")
    audience = (request.POST.get("audience") if request.method == "POST" else "all") or "all"

    def audience_qs(aud: str):
        qs = BotUser.objects.filter(is_banned=False)
        if aud == "active":
            qs = qs.filter(marzban_username__isnull=False).exclude(marzban_username="")
        elif aud == "inactive":
            qs = qs.filter(Q(marzban_username__isnull=True) | Q(marzban_username=""))
        return qs

    if request.method == "POST":
        text = (request.POST.get("message") or "").strip()
        if not text:
            messages.error(request, "متن پیام خالی است.")
            ctx["audience_count"] = audience_qs(audience).count()
            ctx["audience"] = audience
            return render(request, "panel/broadcast.html", ctx)

        if not settings.BOT_TOKEN:
            messages.error(request, "BOT_TOKEN در .env پنل تنظیم نشده است.")
            ctx["audience_count"] = audience_qs(audience).count()
            ctx["audience"] = audience
            return render(request, "panel/broadcast.html", ctx)

        user_ids = list(audience_qs(audience).values_list("user_id", flat=True))
        actor = request.user.get_username()
        batch = create_batch(
            kind="broadcast",
            audience=audience,
            actor=actor,
            text=text,
            total=len(user_ids),
        )
        sent, failed = 0, 0
        for uid in user_ids:
            if _telegram_send(
                int(uid),
                text,
                kind="broadcast",
                actor=actor,
                batch=batch,
            ):
                sent += 1
            else:
                failed += 1
        finish_batch(batch, sent, failed)

        log_action(
            actor,
            "broadcast",
            audience,
            f"batch#{batch.id} sent={sent} failed={failed} | {text[:160]}",
        )
        messages.success(
            request,
            f"ارسال شد: {sent} موفق · {failed} ناموفق — جزئیات در گزارش همین صفحه.",
        )
        return redirect(f"{reverse('panel:broadcast')}?batch={batch.id}")

    batch_id = (request.GET.get("batch") or "").strip()
    selected_batch = None
    failed_rows = []
    if batch_id.isdigit():
        selected_batch = OutboundMessageBatch.objects.filter(id=int(batch_id)).first()
        if selected_batch:
            failed_qs = (
                OutboundMessageLog.objects.filter(batch=selected_batch, status="fail")
                .order_by("id")
            )
            user_map = {
                u.user_id: u
                for u in BotUser.objects.filter(
                    user_id__in=list(failed_qs.values_list("user_id", flat=True))
                )
            }
            for row in failed_qs[:500]:
                user = user_map.get(row.user_id)
                failed_rows.append(
                    {
                        "user_id": row.user_id,
                        "username": getattr(user, "username", "") or "",
                        "error": row.error or "خطای نامشخص",
                        "created_at": row.created_at,
                    }
                )

    ctx["audience_count"] = audience_qs("all").count()
    ctx["audience"] = "all"
    ctx["counts"] = {
        "all": audience_qs("all").count(),
        "active": audience_qs("active").count(),
        "inactive": audience_qs("inactive").count(),
    }
    ctx["batches"] = list(OutboundMessageBatch.objects.all()[:30])
    ctx["selected_batch"] = selected_batch
    ctx["failed_rows"] = failed_rows
    return render(request, "panel/broadcast.html", ctx)


def _parse_plan_form(post) -> dict:
    category = (post.get("category") or "volume").strip()
    if category not in {"volume", "unlimited", "trial"}:
        category = "volume"
    return {
        "plan_id": (post.get("plan_id") or "").strip().lower(),
        "name": (post.get("name") or "").strip(),
        "data_limit_gb": int(post.get("data_limit_gb") or 0),
        "days": int(post.get("days") or 30),
        "price": int(post.get("price") or 0),
        "emoji": (post.get("emoji") or "⚡").strip() or "⚡",
        "sort_order": int(post.get("sort_order") or 0),
        "is_active": post.get("is_active") == "1",
        "category": category,
        "months": max(1, min(12, int(post.get("months") or 1))),
        "bot_only": post.get("bot_only") == "1",
    }


@manager_required
def bot_settings(request):
    seed_default_settings()
    tab = (request.GET.get("tab") or "general").strip()
    if tab == "plans":
        return redirect("panel:plans")
    if tab == "payment":
        return redirect(f"{reverse('panel:bot_settings')}?tab=online")
    cfg = BotSetting.get_many(SETTING_KEYS, DEFAULT_SETTINGS)
    if not (cfg.get("wp_sync_secret") or "").strip():
        import secrets

        cfg["wp_sync_secret"] = secrets.token_urlsafe(32)
        BotSetting.put("wp_sync_secret", cfg["wp_sync_secret"])
    ctx = _base_ctx("settings")
    ctx["cfg"] = cfg
    ctx["tab"] = tab
    if tab == "cards":
        migrate_legacy_single_card()
        ctx["cards"] = list(PaymentCard.objects.all())
        ctx["active_cards"] = sum(1 for c in ctx["cards"] if c.is_active)
        edit_id = request.GET.get("edit")
        ctx["edit_card"] = None
        if edit_id:
            try:
                ctx["edit_card"] = PaymentCard.objects.filter(id=int(edit_id)).first()
            except (TypeError, ValueError):
                ctx["edit_card"] = None
    return render(request, "panel/bot_settings.html", ctx)


@manager_required
def plans_list(request):
    seed_default_plans()
    plans = list(Plan.objects.all().order_by("sort_order", "id"))
    active = sum(1 for plan in plans if plan.is_active)

    cat = (request.GET.get("cat") or "").strip()
    state = (request.GET.get("state") or "").strip()
    src = (request.GET.get("src") or "").strip()
    q = (request.GET.get("q") or "").strip()
    months_raw = (request.GET.get("months") or "").strip()

    shown = plans
    if cat in {"volume", "unlimited", "trial"}:
        shown = [p for p in shown if (p.category or "volume") == cat]
    if state == "active":
        shown = [p for p in shown if p.is_active]
    elif state == "inactive":
        shown = [p for p in shown if not p.is_active]
    if src == "bot":
        shown = [p for p in shown if p.bot_only]
    elif src == "shop":
        shown = [p for p in shown if not p.bot_only]
    if months_raw.isdigit():
        shown = [p for p in shown if int(p.months or 1) == int(months_raw)]
    if q:
        needle = q.lower()
        shown = [
            p
            for p in shown
            if needle in (p.name or "").lower() or needle in (p.id or "").lower()
        ]

    ctx = _base_ctx("plans")
    ctx["plans"] = shown
    ctx["list_stats"] = {
        "total": len(plans),
        "active": active,
        "inactive": len(plans) - active,
        "shown": len(shown),
        "volume": sum(1 for p in plans if (p.category or "volume") == "volume"),
        "unlimited": sum(1 for p in plans if p.category == "unlimited"),
        "trial": sum(1 for p in plans if p.category == "trial"),
        "bot": sum(1 for p in plans if p.bot_only),
    }
    ctx["filters"] = {
        "cat": cat,
        "state": state,
        "src": src,
        "q": q,
        "months": months_raw,
    }
    return render(request, "panel/plans.html", ctx)


@manager_required
@require_POST
def bot_settings_save(request):
    seed_default_settings()
    section = (request.POST.get("section") or "general").strip()

    def flag(name: str) -> str:
        return "1" if request.POST.get(name) == "1" else "0"

    data: dict[str, str] = {}

    volume_val: int | None = None
    if section == "general":
        percent_raw = (request.POST.get("referral_percent") or "0").strip()
        try:
            percent_val = max(0, min(100, int(percent_raw)))
        except ValueError:
            percent_val = 0
        volume_raw = (request.POST.get("volume_price_per_gb") or "3000").strip()
        try:
            volume_val = max(0, int(volume_raw))
        except ValueError:
            volume_val = 3000
        data = {
            "shop_enabled": flag("shop_enabled"),
            "maintenance_mode": flag("maintenance_mode"),
            "maintenance_message": (request.POST.get("maintenance_message") or "").strip(),
            "welcome_message": (request.POST.get("welcome_message") or "").strip(),
            "help_message": (request.POST.get("help_message") or "").strip(),
            "referral_enabled": flag("referral_enabled"),
            "referral_percent": str(percent_val),
            "guide_button_enabled": flag("guide_button_enabled"),
            "volume_price_per_gb": str(volume_val),
        }
    elif section == "online":
        data = {
            "online_payment_enabled": flag("online_payment_enabled"),
            "zarinpal_merchant": (request.POST.get("zarinpal_merchant") or "").strip(),
            "wp_site_url": (request.POST.get("wp_site_url") or "").strip().rstrip("/"),
            "wp_sync_secret": (request.POST.get("wp_sync_secret") or "").strip()
            or BotSetting.get("wp_sync_secret", ""),
        }
        if data["online_payment_enabled"] == "0" and BotSetting.get("card_payment_enabled", "1") == "0":
            messages.error(request, "حداقل یکی از روش‌های آنلاین یا کارت‌به‌کارت باید فعال باشد.")
            return redirect(f"{reverse('panel:bot_settings')}?tab=online")
        site = data["wp_site_url"].lower()
        if data["online_payment_enabled"] == "1":
            if not site.startswith("http://") and not site.startswith("https://"):
                messages.error(
                    request,
                    "برای پرداخت آنلاین، آدرس عمومی فروشگاه وردپرس را وارد کنید.",
                )
                return redirect(f"{reverse('panel:bot_settings')}?tab=online")
            if any(
                bad in site
                for bad in (
                    "://localhost",
                    "://127.0.0.1",
                    "://0.0.0.0",
                    "://192.168.",
                    "://10.",
                )
            ):
                messages.error(
                    request,
                    "آدرس localhost یا آی‌پی داخلی قابل استفاده در تلگرام نیست. دامنه عمومی وردپرس را بگذارید.",
                )
                return redirect(f"{reverse('panel:bot_settings')}?tab=online")
    elif section == "cards":
        data = {
            "card_payment_enabled": flag("card_payment_enabled"),
        }
        if data["card_payment_enabled"] == "0" and BotSetting.get("online_payment_enabled", "1") == "0":
            messages.error(request, "حداقل یکی از روش‌های آنلاین یا کارت‌به‌کارت باید فعال باشد.")
            return redirect(f"{reverse('panel:bot_settings')}?tab=cards")
        if data["card_payment_enabled"] == "1":
            migrate_legacy_single_card()
            if not PaymentCard.objects.filter(is_active=True).exists():
                messages.error(
                    request,
                    "برای فعال بودن کارت‌به‌کارت حداقل یک کارت فعال لازم است.",
                )
                return redirect(f"{reverse('panel:bot_settings')}?tab=cards")
    elif section == "support":
        data = {
            "support_username": (request.POST.get("support_username") or "").strip(),
            "support_email": (request.POST.get("support_email") or "").strip(),
            "support_text": (request.POST.get("support_text") or "").strip(),
        }
    else:
        messages.error(request, "بخش نامعتبر است.")
        return redirect("panel:bot_settings")

    BotSetting.put_many(data)
    log_action(request.user.get_username(), "settings", section)
    if section == "general" and volume_val is not None:
        from .plan_defaults import apply_volume_plan_prices

        updated_plans = apply_volume_plan_prices(volume_val, force=True)
        messages.success(
            request,
            "تنظیمات ذخیره شد. "
            f"قیمت هر گیگابایت: {volume_val:,} تومان"
            + (
                f" — قیمت {updated_plans} پلن حجمی به‌روز شد."
                if updated_plans
                else " — قیمت پلن‌های حجمی از قبل هماهنگ بود."
            ),
        )
    else:
        messages.success(request, "تنظیمات ذخیره شد و بلافاصله در ربات اعمال می‌شود.")
    return redirect(f"{reverse('panel:bot_settings')}?tab={section}")


def _validate_plan_data(data: dict, *, is_edit: bool) -> list[str]:
    errors: list[str] = []
    if not is_edit:
        if not data["plan_id"] or not data["plan_id"].replace("_", "").isalnum():
            errors.append("شناسه پلن فقط حروف انگلیسی کوچک، عدد و _ باشد (مثلاً plan_10g).")
        elif Plan.objects.filter(id=data["plan_id"]).exists():
            errors.append("این شناسه قبلاً ثبت شده است.")
    if not data["name"]:
        errors.append("نام پلن الزامی است.")
    if data["category"] == "volume" and data["data_limit_gb"] <= 0:
        errors.append("برای پلن حجمی، حجم باید بزرگ‌تر از صفر باشد.")
    if data["category"] != "volume" and data["data_limit_gb"] < 0:
        errors.append("حجم نمی‌تواند منفی باشد.")
    if data["days"] <= 0:
        errors.append("مدت باید بزرگ‌تر از صفر باشد.")
    if data["price"] < 0:
        errors.append("قیمت نمی‌تواند منفی باشد.")
    return errors


@manager_required
def plan_create(request):
    seed_default_plans()
    ctx = _base_ctx("plans")
    ctx["form"] = {
        "plan_id": "",
        "name": "",
        "data_limit_gb": 10,
        "days": 30,
        "price": 0,
        "emoji": "⚡",
        "sort_order": Plan.objects.count() + 1,
        "is_active": True,
        "category": "volume",
        "months": 1,
        "bot_only": True,
    }
    ctx["is_edit"] = False

    if request.method == "POST":
        data = _parse_plan_form(request.POST)
        ctx["form"] = data
        errors = _validate_plan_data(data, is_edit=False)

        if errors:
            for err in errors:
                messages.error(request, err)
            return render(request, "panel/plan_form.html", ctx)

        Plan.objects.create(
            id=data["plan_id"],
            name=data["name"],
            data_limit_gb=data["data_limit_gb"],
            days=data["days"],
            price=data["price"],
            emoji=data["emoji"],
            sort_order=data["sort_order"],
            is_active=data["is_active"],
            category=data["category"],
            months=data["months"],
            bot_only=data["bot_only"],
        )
        messages.success(request, f"پلن «{data['name']}» اضافه شد.")
        from .wordpress_sync import push_plans_after_change

        push_plans_after_change(request)
        return redirect("panel:plans")

    return render(request, "panel/plan_form.html", ctx)


@manager_required
def plan_edit(request, plan_id: str):
    plan = get_object_or_404(Plan, id=plan_id)
    ctx = _base_ctx("plans")
    ctx["is_edit"] = True
    ctx["plan"] = plan
    ctx["form"] = {
        "plan_id": plan.id,
        "name": plan.name,
        "data_limit_gb": plan.data_limit_gb,
        "days": plan.days,
        "price": plan.price,
        "emoji": plan.emoji,
        "sort_order": plan.sort_order,
        "is_active": plan.is_active,
        "category": plan.category or "volume",
        "months": plan.months or 1,
        "bot_only": plan.bot_only,
    }

    if request.method == "POST":
        data = _parse_plan_form(request.POST)
        ctx["form"] = {**data, "plan_id": plan.id}
        errors = _validate_plan_data(data, is_edit=True)

        if errors:
            for err in errors:
                messages.error(request, err)
            return render(request, "panel/plan_form.html", ctx)

        plan.name = data["name"]
        plan.data_limit_gb = data["data_limit_gb"]
        plan.days = data["days"]
        plan.price = data["price"]
        plan.emoji = data["emoji"]
        plan.sort_order = data["sort_order"]
        plan.is_active = data["is_active"]
        plan.category = data["category"]
        plan.months = data["months"]
        plan.bot_only = data["bot_only"]
        plan.save()
        messages.success(request, "پلن به‌روزرسانی شد.")
        from .wordpress_sync import push_plans_after_change

        push_plans_after_change(request)
        return redirect("panel:plans")

    return render(request, "panel/plan_form.html", ctx)


@manager_required
@require_POST
def plan_toggle(request, plan_id: str):
    plan = get_object_or_404(Plan, id=plan_id)
    plan.is_active = not plan.is_active
    plan.save(update_fields=["is_active"])
    state = "فعال" if plan.is_active else "غیرفعال"
    messages.success(request, f"پلن «{plan.name}» {state} شد.")
    from .wordpress_sync import push_plans_after_change

    push_plans_after_change(request)
    return redirect("panel:plans")


@manager_required
@require_POST
def plan_delete(request, plan_id: str):
    plan = get_object_or_404(Plan, id=plan_id)
    if Order.objects.filter(plan_name=plan_id).exists():
        messages.error(
            request,
            f"پلن «{plan.name}» در سفارش‌ها استفاده شده و قابل حذف نیست. می‌توانید آن را غیرفعال کنید.",
        )
        return redirect("panel:plans")
    name = plan.name
    plan.delete()
    messages.success(request, f"پلن «{name}» حذف شد.")
    from .wordpress_sync import push_plans_after_change

    push_plans_after_change(request)
    return redirect("panel:plans")


def _sync_legacy_card_setting() -> None:
    active = PaymentCard.objects.filter(is_active=True).order_by("sort_order", "id").first()
    if active:
        BotSetting.put("card_number", format_card_number(active.number))
        BotSetting.put("card_holder", active.holder or "")


@manager_required
@require_POST
def payment_card_add(request):
    migrate_legacy_single_card()
    number = normalize_card_number(request.POST.get("number") or "")
    holder = (request.POST.get("holder") or "").strip()
    bank = (request.POST.get("bank") or "").strip()
    if len(number) < 16:
        messages.error(request, "شماره کارت باید حداقل ۱۶ رقم باشد.")
        return redirect(f"{reverse('panel:bot_settings')}?tab=cards")
    if PaymentCard.objects.filter(number=number).exists():
        messages.error(request, "این شماره کارت قبلاً ثبت شده است.")
        return redirect(f"{reverse('panel:bot_settings')}?tab=cards")
    sort_order = (PaymentCard.objects.count() or 0) + 1
    PaymentCard.objects.create(
        number=number,
        holder=holder,
        bank=bank,
        is_active=True,
        sort_order=sort_order,
    )
    _sync_legacy_card_setting()
    log_action(request.user.get_username(), "settings", "card_add")
    messages.success(request, "کارت اضافه شد.")
    return redirect(f"{reverse('panel:bot_settings')}?tab=cards")


@manager_required
@require_POST
def payment_card_edit(request, card_id: int):
    migrate_legacy_single_card()
    card = get_object_or_404(PaymentCard, id=card_id)
    number = normalize_card_number(request.POST.get("number") or "")
    holder = (request.POST.get("holder") or "").strip()
    bank = (request.POST.get("bank") or "").strip()
    if len(number) < 16:
        messages.error(request, "شماره کارت باید حداقل ۱۶ رقم باشد.")
        return redirect(f"{reverse('panel:bot_settings')}?tab=cards&edit={card_id}")
    clash = PaymentCard.objects.filter(number=number).exclude(id=card.id).first()
    if clash:
        messages.error(request, "این شماره کارت قبلاً برای کارت دیگری ثبت شده است.")
        return redirect(f"{reverse('panel:bot_settings')}?tab=cards&edit={card_id}")
    card.number = number
    card.holder = holder
    card.bank = bank
    card.save(update_fields=["number", "holder", "bank"])
    _sync_legacy_card_setting()
    log_action(request.user.get_username(), "settings", f"card_edit:{card.id}")
    messages.success(request, "کارت به‌روزرسانی شد.")
    return redirect(f"{reverse('panel:bot_settings')}?tab=cards")


@manager_required
@require_POST
def payment_card_toggle(request, card_id: int):
    migrate_legacy_single_card()
    card = get_object_or_404(PaymentCard, id=card_id)
    if card.is_active and PaymentCard.objects.filter(is_active=True).count() <= 1:
        if BotSetting.get("card_payment_enabled", "1") == "1":
            messages.error(
                request,
                "حداقل یک کارت فعال لازم است. اول کارت‌به‌کارت را خاموش کنید یا کارت دیگری فعال کنید.",
            )
            return redirect(f"{reverse('panel:bot_settings')}?tab=cards")
    card.is_active = not card.is_active
    card.save(update_fields=["is_active"])
    state = "فعال" if card.is_active else "غیرفعال"
    log_action(request.user.get_username(), "settings", f"card_toggle:{card.id}")
    messages.success(request, f"کارت {state} شد.")
    return redirect(f"{reverse('panel:bot_settings')}?tab=cards")


@manager_required
@require_POST
def payment_card_delete(request, card_id: int):
    migrate_legacy_single_card()
    card = get_object_or_404(PaymentCard, id=card_id)
    if card.is_active and PaymentCard.objects.filter(is_active=True).count() <= 1:
        if BotSetting.get("card_payment_enabled", "1") == "1":
            messages.error(
                request,
                "نمی‌توان آخرین کارت فعال را حذف کرد مگر اینکه کارت‌به‌کارت خاموش باشد.",
            )
            return redirect(f"{reverse('panel:bot_settings')}?tab=cards")
    card.delete()
    log_action(request.user.get_username(), "settings", f"card_delete:{card_id}")
    messages.success(request, "کارت حذف شد.")
    return redirect(f"{reverse('panel:bot_settings')}?tab=cards")

