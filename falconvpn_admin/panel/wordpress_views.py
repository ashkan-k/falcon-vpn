"""API فروشگاه وردپرس: پلن، شروع پرداخت ربات، و ثبت پرداخت فینوپال."""
from __future__ import annotations

import re

from django.http import JsonResponse
from django.shortcuts import redirect
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .access import manager_required
from .models import BotSetting
from .wordpress_sync import (
    authorized,
    mark_token_paid,
    plans_payload,
    push_plans_to_wordpress,
    register_shop_sale,
    request_json,
    session_for_token,
)


def _json(data: dict, status: int = 200) -> JsonResponse:
    return JsonResponse(data, status=status, json_dumps_params={"ensure_ascii": False})


@csrf_exempt
def plans_api(request):
    if request.method != "GET":
        return _json({"ok": False, "error": "method"}, 405)
    if not authorized(request):
        return _json({"ok": False, "error": "unauthorized"}, 403)
    return _json({"ok": True, "plans": plans_payload()})


@csrf_exempt
def session_api(request, token: str):
    if request.method != "GET":
        return _json({"ok": False, "error": "method"}, 405)
    if not authorized(request):
        return _json({"ok": False, "error": "unauthorized"}, 403)
    status, payload = session_for_token(token)
    return _json(payload, status)


@csrf_exempt
def paid_api(request):
    if request.method != "POST":
        return _json({"ok": False, "error": "method"}, 405)
    if not authorized(request):
        return _json({"ok": False, "error": "unauthorized"}, 403)
    body = request_json(request)
    token = str(body.get("token") or "")
    try:
        wc_order_id = int(body.get("wc_order_id") or 0)
        amount_toman = int(body.get("amount_toman") or 0)
        amount_rial = int(body.get("amount_rial") or 0)
    except (TypeError, ValueError):
        return _json({"ok": False, "error": "مبلغ یا شماره سفارش نامعتبر است."}, 400)
    ref_id = str(body.get("ref_id") or "")[:120]
    status, payload = mark_token_paid(token, ref_id, wc_order_id, amount_toman, amount_rial)
    return _json(payload, status)


@csrf_exempt
def shop_sale_api(request):
    if request.method != "POST":
        return _json({"ok": False, "error": "method"}, 405)
    if not authorized(request):
        return _json({"ok": False, "error": "unauthorized"}, 403)
    body = request_json(request)
    plan_id = str(body.get("plan_id") or "").strip()
    if not re.fullmatch(r"[a-z0-9_]{1,64}", plan_id):
        return _json({"ok": False, "error": "شناسه پلن نامعتبر است."}, 400)
    try:
        telegram_id = int(body.get("telegram_id") or 0)
        amount_toman = int(body.get("amount_toman") or 0)
        wc_order_id = int(body.get("wc_order_id") or 0)
    except (TypeError, ValueError):
        return _json({"ok": False, "error": "اطلاعات سفارش ناقص است."}, 400)
    if wc_order_id <= 0:
        return _json({"ok": False, "error": "شماره سفارش فروشگاه لازم است."}, 400)
    status, payload = register_shop_sale(
        plan_id=plan_id,
        telegram_id=telegram_id,
        amount_toman=amount_toman,
        wc_order_id=wc_order_id,
        ref_id=str(body.get("ref_id") or "")[:120],
        customer_name=str(body.get("customer_name") or "")[:128],
    )
    return _json(payload, status)


@manager_required
@require_POST
def sync_plans_now(request):
    from django.contrib import messages

    if not (BotSetting.get("wp_site_url", "") or "").strip():
        messages.error(request, "اول آدرس فروشگاه و کلید مشترک را در تنظیمات پرداخت ذخیره کنید.")
        return redirect("panel:plans")
    ok, detail = push_plans_to_wordpress()
    if ok:
        messages.success(request, detail)
    else:
        messages.error(request, detail)
    return redirect("panel:plans")
