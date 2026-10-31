"""حسابداری شراکت ۵۰/۵۰: فروش نقدی، هزینه و برداشت شرکا."""
from __future__ import annotations

from datetime import date, timedelta

from django.contrib import messages
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .access import manager_required
from .jalali import from_jalali, jalali_month_start, to_jalali
from .labels import payment_method_label, resolve_order_pay_method
from .models import (
    AccountingExpense,
    AccountingSkip,
    AccountingWithdrawal,
    BotSetting,
    Order,
    Payment,
    Plan,
    Refund,
)
from .services import log_action
from .views import _base_ctx

CASH_METHODS = {"card", "online"}
PARTNER_A = "accounting_partner_a"
PARTNER_B = "accounting_partner_b"
DEFAULT_A = "شریک اول"
DEFAULT_B = "شریک دوم"

EXPENSE_CATEGORIES = dict(AccountingExpense.CATEGORY_CHOICES)


def _parse_jalali(text: str) -> date | None:
    raw = (text or "").strip().translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789"))
    raw = raw.replace("-", "/").replace(".", "/")
    parts = [p for p in raw.split("/") if p]
    if len(parts) != 3:
        return None
    try:
        jy, jm, jd = (int(parts[0]), int(parts[1]), int(parts[2]))
        gy, gm, gd = from_jalali(jy, jm, jd)
        return date(gy, gm, gd)
    except (ValueError, OverflowError):
        return None


def _jalali_text(day: date) -> str:
    jy, jm, jd = to_jalali(day.year, day.month, day.day)
    return f"{jy:04d}/{jm:02d}/{jd:02d}"


def _month_after(day: date) -> date:
    jy, jm, _jd = to_jalali(day.year, day.month, day.day)
    jm += 1
    if jm > 12:
        jm = 1
        jy += 1
    gy, gm, gd = from_jalali(jy, jm, 1)
    return date(gy, gm, gd)


def _period(request) -> tuple[str, date | None, date | None, str]:
    """بازه گزارش. تاریخ پایان شامل خود آن روز است."""
    today = timezone.localdate()
    key = (request.GET.get("range") or request.POST.get("range") or "month").strip()
    if key == "all":
        return "all", None, None, "از ابتدا"
    if key == "today":
        return "today", today, today, "امروز"
    if key == "prev":
        start = jalali_month_start(today) - timedelta(days=1)
        start = jalali_month_start(start)
        end = jalali_month_start(today) - timedelta(days=1)
        return "prev", start, end, "ماه قبل"
    if key == "custom":
        start = _parse_jalali(request.GET.get("start") or request.POST.get("start") or "")
        end = _parse_jalali(request.GET.get("end") or request.POST.get("end") or "")
        if start and end and end < start:
            start, end = end, start
        if start or end:
            label = f"{_jalali_text(start) if start else '…'} تا {_jalali_text(end) if end else '…'}"
            return "custom", start, end, label
        key = "month"
    start = jalali_month_start(today)
    end = _month_after(today) - timedelta(days=1)
    return "month", start, end, "این ماه"


def _query(key: str, start: date | None, end: date | None) -> str:
    from urllib.parse import urlencode

    params = {"range": key}
    if key == "custom":
        if start:
            params["start"] = _jalali_text(start)
        if end:
            params["end"] = _jalali_text(end)
    return urlencode(params)


def _partner_names() -> tuple[str, str]:
    return (
        (BotSetting.get(PARTNER_A, DEFAULT_A) or DEFAULT_A).strip() or DEFAULT_A,
        (BotSetting.get(PARTNER_B, DEFAULT_B) or DEFAULT_B).strip() or DEFAULT_B,
    )


def _payer_label(code: str, name_a: str, name_b: str) -> str:
    if code == "a":
        return f"جیب {name_a}"
    if code == "b":
        return f"جیب {name_b}"
    return "صندوق مشترک"


def _sale_rows(start: date | None, end: date | None, skipped: set[int] | None = None) -> list[dict]:
    if skipped is None:
        skipped = set(AccountingSkip.objects.values_list("order_id", flat=True))
    qs = Order.objects.filter(status="paid")
    if start:
        qs = qs.filter(created_at__date__gte=start)
    if end:
        qs = qs.filter(created_at__date__lte=end)
    orders = list(qs.order_by("-created_at"))
    ids = [order.id for order in orders]
    types: dict[int, list[str]] = {}
    if ids:
        for payment in Payment.objects.filter(order_id__in=ids).order_by("id"):
            types.setdefault(payment.order_id, []).append(payment.payment_type)
    plans = {plan.id: plan.name for plan in Plan.objects.all()}
    rows = []
    for order in orders:
        method = resolve_order_pay_method(
            order.payment_method,
            payment_types=types.get(order.id),
            has_receipt=bool(order.receipt_file),
        )
        if order.id in skipped:
            bucket = "skipped"
        elif method in CASH_METHODS:
            bucket = "cash"
        elif method == "wallet":
            bucket = "wallet"
        else:
            bucket = "unknown"
        rows.append(
            {
                "order": order,
                "method": method,
                "method_label": payment_method_label(method),
                "bucket": bucket,
                "plan": plans.get(order.plan_name) or order.plan_name,
                "amount": int(order.amount or 0),
            }
        )
    return rows


def _settlement(cash: int, expenses, withdrawals, name_a: str, name_b: str) -> dict:
    shared = sum(item.amount for item in expenses if item.paid_by == "pool")
    paid_a = sum(item.amount for item in expenses if item.paid_by == "a")
    paid_b = sum(item.amount for item in expenses if item.paid_by == "b")
    net = cash - shared - paid_a - paid_b
    share_a = net // 2
    share_b = net - share_a
    taken_a = sum(item.amount for item in withdrawals if item.partner == "a")
    taken_b = sum(item.amount for item in withdrawals if item.partner == "b")
    return {
        "cash": cash,
        "shared": shared,
        "paid_a": paid_a,
        "paid_b": paid_b,
        "expenses": shared + paid_a + paid_b,
        "net": net,
        "share_a": share_a,
        "share_b": share_b,
        "taken_a": taken_a,
        "taken_b": taken_b,
        "due_a": share_a + paid_a - taken_a,
        "due_b": share_b + paid_b - taken_b,
        "name_a": name_a,
        "name_b": name_b,
    }


def _redirect_back(request):
    key, start, end, _label = _period(request)
    query = _query(key, start, end)
    url = reverse("panel:accounting")
    return redirect(f"{url}?{query}" if query else url)


def _positive_amount(raw: str) -> int | None:
    text = (raw or "").strip().translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789"))
    for char in (",", "٬", "،", " ", "تومان"):
        text = text.replace(char, "")
    if not text.isdigit():
        return None
    value = int(text)
    if value <= 0:
        return None
    return value


@manager_required
def accounting(request):
    if request.method == "POST":
        return _handle_post(request)

    key, start, end, label = _period(request)
    name_a, name_b = _partner_names()
    skipped = set(AccountingSkip.objects.values_list("order_id", flat=True))
    sales = _sale_rows(start, end, skipped)
    cash_rows = [row for row in sales if row["bucket"] == "cash"]
    wallet_rows = [row for row in sales if row["bucket"] == "wallet"]
    unknown_rows = [row for row in sales if row["bucket"] == "unknown"]
    skipped_rows = [row for row in sales if row["bucket"] == "skipped" and row["method"] in CASH_METHODS]
    cash = sum(row["amount"] for row in cash_rows)
    card = sum(row["amount"] for row in cash_rows if row["method"] == "card")
    online = sum(row["amount"] for row in cash_rows if row["method"] == "online")
    wallet = sum(row["amount"] for row in wallet_rows)
    unknown = sum(row["amount"] for row in unknown_rows)

    expense_qs = AccountingExpense.objects.all()
    withdrawal_qs = AccountingWithdrawal.objects.all()
    if start:
        expense_qs = expense_qs.filter(spent_on__gte=start)
        withdrawal_qs = withdrawal_qs.filter(taken_on__gte=start)
    if end:
        expense_qs = expense_qs.filter(spent_on__lte=end)
        withdrawal_qs = withdrawal_qs.filter(taken_on__lte=end)
    expenses = list(expense_qs)
    withdrawals = list(withdrawal_qs)
    period = _settlement(cash, expenses, withdrawals, name_a, name_b)

    all_sales = _sale_rows(None, None, skipped)
    all_cash_rows = [row for row in all_sales if row["bucket"] == "cash"]
    all_cash = sum(row["amount"] for row in all_cash_rows)
    all_card = sum(row["amount"] for row in all_cash_rows if row["method"] == "card")
    all_online = sum(row["amount"] for row in all_cash_rows if row["method"] == "online")
    all_skipped = [row for row in all_sales if row["bucket"] == "skipped" and row["method"] in CASH_METHODS]
    lifetime = _settlement(
        all_cash,
        list(AccountingExpense.objects.all()),
        list(AccountingWithdrawal.objects.all()),
        name_a,
        name_b,
    )

    refund_qs = Refund.objects.all()
    if start:
        refund_qs = refund_qs.filter(created_at__date__gte=start)
    if end:
        refund_qs = refund_qs.filter(created_at__date__lte=end)
    refunds = int(refund_qs.aggregate(s=Sum("amount"))["s"] or 0)

    methods: dict[str, dict] = {}
    plans: dict[str, dict] = {}
    for row in cash_rows:
        bucket = methods.setdefault(row["method_label"], {"label": row["method_label"], "count": 0, "amount": 0})
        bucket["count"] += 1
        bucket["amount"] += row["amount"]
        plan = plans.setdefault(row["plan"], {"label": row["plan"], "count": 0, "amount": 0})
        plan["count"] += 1
        plan["amount"] += row["amount"]
    method_rows = sorted(methods.values(), key=lambda item: item["amount"], reverse=True)
    plan_rows = sorted(plans.values(), key=lambda item: item["amount"], reverse=True)
    max_method = method_rows[0]["amount"] if method_rows else 1
    max_plan = plan_rows[0]["amount"] if plan_rows else 1

    for item in expenses:
        item.payer_label = _payer_label(item.paid_by, name_a, name_b)
        item.category_label = EXPENSE_CATEGORIES.get(item.category, item.category)
    for item in withdrawals:
        item.partner_label = name_a if item.partner == "a" else name_b

    ctx = _base_ctx("accounting")
    ctx.update(
        {
            "range_key": key,
            "range_label": label,
            "start_text": _jalali_text(start) if start else "",
            "end_text": _jalali_text(end) if end else "",
            "today_text": _jalali_text(timezone.localdate()),
            "name_a": name_a,
            "name_b": name_b,
            "cash": cash,
            "card": card,
            "online": online,
            "wallet": wallet,
            "unknown": unknown,
            "skipped_count": len(skipped_rows),
            "skipped_amount": sum(row["amount"] for row in skipped_rows),
            "lifetime_card": all_card,
            "lifetime_online": all_online,
            "lifetime_skipped_count": len(all_skipped),
            "lifetime_skipped_amount": sum(row["amount"] for row in all_skipped),
            "refunds": refunds,
            "period": period,
            "lifetime": lifetime,
            "expenses": expenses,
            "withdrawals": withdrawals,
            "categories": AccountingExpense.CATEGORY_CHOICES,
            "category_labels": EXPENSE_CATEGORIES,
            "method_rows": method_rows,
            "plan_rows": plan_rows,
            "max_method": max_method,
            "max_plan": max_plan,
            "recent": cash_rows[:12],
            "cash_count": len(cash_rows),
            "wallet_count": len(wallet_rows),
        }
    )
    return render(request, "panel/accounting.html", ctx)


def _handle_post(request):
    action = (request.POST.get("action") or "").strip()
    admin = request.user.get_username()
    name_a, name_b = _partner_names()

    if action == "partners":
        next_a = (request.POST.get("name_a") or "").strip()[:40]
        next_b = (request.POST.get("name_b") or "").strip()[:40]
        if not next_a or not next_b:
            messages.error(request, "نام هر دو شریک لازم است.")
            return _redirect_back(request)
        BotSetting.put(PARTNER_A, next_a)
        BotSetting.put(PARTNER_B, next_b)
        log_action(admin, "partner_rename", f"{next_a} / {next_b}", request=request)
        messages.success(request, "نام شرکا ذخیره شد.")
        return _redirect_back(request)

    if action == "expense":
        title = (request.POST.get("title") or "").strip()
        amount = _positive_amount(request.POST.get("amount") or "")
        category = (request.POST.get("category") or "other").strip()
        paid_by = (request.POST.get("paid_by") or "pool").strip()
        spent_on = _parse_jalali(request.POST.get("spent_on") or "") or timezone.localdate()
        note = (request.POST.get("note") or "").strip()[:255]
        if not title or amount is None:
            messages.error(request, "عنوان و مبلغ هزینه را درست وارد کنید.")
            return _redirect_back(request)
        if category not in EXPENSE_CATEGORIES or paid_by not in {"pool", "a", "b"}:
            messages.error(request, "دسته یا پرداخت‌کننده نامعتبر است.")
            return _redirect_back(request)
        AccountingExpense.objects.create(
            title=title[:160],
            category=category,
            amount=amount,
            paid_by=paid_by,
            note=note,
            spent_on=spent_on,
            created_by=admin,
        )
        log_action(admin, "expense_create", title[:160], f"{amount} تومان", request=request)
        messages.success(request, "هزینه ثبت شد.")
        return _redirect_back(request)

    if action == "expense_delete":
        row = get_object_or_404(AccountingExpense, id=request.POST.get("id") or 0)
        title = row.title
        row.delete()
        log_action(admin, "expense_delete", title, request=request)
        messages.success(request, "هزینه حذف شد.")
        return _redirect_back(request)

    if action == "withdrawal":
        partner = (request.POST.get("partner") or "").strip()
        amount = _positive_amount(request.POST.get("amount") or "")
        taken_on = _parse_jalali(request.POST.get("taken_on") or "") or timezone.localdate()
        note = (request.POST.get("note") or "").strip()[:255]
        if partner not in {"a", "b"} or amount is None:
            messages.error(request, "شریک و مبلغ برداشت را درست وارد کنید.")
            return _redirect_back(request)
        AccountingWithdrawal.objects.create(
            partner=partner,
            amount=amount,
            note=note,
            taken_on=taken_on,
            created_by=admin,
        )
        who = name_a if partner == "a" else name_b
        log_action(admin, "withdrawal_create", who, f"{amount} تومان", request=request)
        messages.success(request, f"برداشت {who} ثبت شد.")
        return _redirect_back(request)

    if action == "withdrawal_delete":
        row = get_object_or_404(AccountingWithdrawal, id=request.POST.get("id") or 0)
        who = name_a if row.partner == "a" else name_b
        row.delete()
        log_action(admin, "withdrawal_delete", who, request=request)
        messages.success(request, "برداشت حذف شد.")
        return _redirect_back(request)

    if action == "settle_reset":
        return accounting_settle_reset(request)

    messages.error(request, "عملیات نامعتبر است.")
    return _redirect_back(request)


@manager_required
@require_POST
def accounting_settle_reset(request):
    """
    بعد از تقسیم پول بین شرکا: همه سفارش‌های پرداخت‌شده تا این لحظه
    از حسابداری خارج می‌شوند و هزینه/برداشت‌ها پاک می‌شود تا مانده صفر شود.
    سفارش‌های بعدی دوباره وارد حساب می‌شوند. VPN و وضعیت سفارش عوض نمی‌شود.
    """
    admin = request.user.get_username()
    skipped = set(AccountingSkip.objects.values_list("order_id", flat=True))
    paid_ids = list(Order.objects.filter(status="paid").values_list("id", flat=True))
    to_skip = [oid for oid in paid_ids if oid not in skipped]
    created = 0
    if to_skip:
        AccountingSkip.objects.bulk_create(
            [
                AccountingSkip(order_id=oid, created_by=admin)
                for oid in to_skip
            ],
            ignore_conflicts=True,
        )
        created = len(to_skip)

    expense_count = AccountingExpense.objects.count()
    withdrawal_count = AccountingWithdrawal.objects.count()
    AccountingExpense.objects.all().delete()
    AccountingWithdrawal.objects.all().delete()

    log_action(
        admin,
        "accounting_settle",
        f"orders={created}",
        f"expenses={expense_count}, withdrawals={withdrawal_count}",
        request=request,
    )
    messages.success(
        request,
        f"حسابداری تا این لحظه صفر شد: {created} سفارش از سهم خارج شد"
        f"، {expense_count} هزینه و {withdrawal_count} برداشت پاک شد. "
        "سفارش‌های جدید از این به بعد دوباره در حساب می‌آیند.",
    )
    next_url = (request.POST.get("next") or "").strip()
    if next_url.startswith("/"):
        return redirect(next_url)
    return redirect("panel:accounting")
