"""تست راند ۳ برای پنل: نوع پلن/فیلترها، قفل بررسی رسید، و صفحه /s/ افزودن VPN.

اجرا:
    falconvpn_admin\\.venv\\Scripts\\python.exe scripts/sim/round3_panel_test.py
"""
from __future__ import annotations

import base64
import json
import os
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "falconvpn_admin"))
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
os.environ["DJANGO_DEBUG"] = "1"
os.environ.setdefault("DB_PATH", str(ROOT / "scripts" / "sim" / "state" / "bot_sim.db"))
os.environ.setdefault("GUIDE_SECRET", "round3-guide-secret")

import django  # noqa: E402

django.setup()

from django.conf import settings  # noqa: E402
from django.contrib.auth import get_user_model  # noqa: E402
from django.db import connection  # noqa: E402
from django.test import Client  # noqa: E402

from panel.guide_views import _sign  # noqa: E402
from panel.models import BotUser, Order, Payment, Plan  # noqa: E402

settings.GUIDE_SECRET = os.environ["GUIDE_SECRET"]
settings.BOT_TOKEN = ""  # ارسال تلگرام در تست غیرفعال شود

FAILS: list[str] = []
USER_ID = 704512309
TEST_USER = 777000123
MARZ = "http://127.0.0.1:8099"


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"{'PASS' if ok else 'FAIL'} {name}" + (f" - {detail}" if detail else ""))
    if not ok:
        FAILS.append(name)


def post_json(url: str, payload: dict) -> dict:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def token_for(username: str) -> str:
    payload = base64.urlsafe_b64encode(username.encode()).decode().rstrip("=")
    return f"{payload}.{_sign(payload)}"


def main() -> None:
    user = get_user_model().objects.filter(is_superuser=True).first()
    if user is None:
        user = get_user_model().objects.create_superuser("qa_admin", "qa@example.com", "qa-pass-1234")
    c = Client()
    c.force_login(user)

    # ── پنل: ساخت پلن نامحدود و حجمی ──
    print("\n=== پنل: نوع پلن و اعتبارسنجی ===")
    pid = "qa_r3_unl"
    Plan.objects.filter(id=pid).delete()
    res = c.post(
        "/falcon/plans/add/",
        {
            "plan_id": pid,
            "name": "QA Unlimited R3",
            "category": "unlimited",
            "months": "3",
            "data_limit_gb": "0",
            "days": "90",
            "price": "300000",
            "emoji": "♾",
            "sort_order": "97",
            "is_active": "1",
            "bot_only": "1",
        },
        HTTP_HOST="127.0.0.1",
        follow=True,
    )
    plan = Plan.objects.filter(id=pid).first()
    check("پلن نامحدود با حجم ۰ ساخته شد", bool(plan) and plan.category == "unlimited" and plan.data_limit_gb == 0)
    if plan:
        check("مدت ماه پلن نامحدود ذخیره شد", plan.months == 3, str(plan.months))

    html_unl = c.get("/falcon/plans/?cat=unlimited", HTTP_HOST="127.0.0.1").content.decode("utf-8")
    html_vol = c.get("/falcon/plans/?cat=volume", HTTP_HOST="127.0.0.1").content.decode("utf-8")
    check("فیلتر نامحدود پلن را نشان می‌دهد", "QA Unlimited R3" in html_unl)
    check("فیلتر حجمی پلن نامحدود را حذف می‌کند", "QA Unlimited R3" not in html_vol)
    check("کارت آمار نوع پلن لینک فیلتر دارد", 'href="?cat=unlimited"' in html_unl)
    check("کارت آمار ربات لینک فیلتر src دارد", 'href="?src=bot"' in html_unl and "🤖 ربات" in html_unl)

    res = c.post(
        "/falcon/plans/add/",
        {
            "plan_id": "qa_r3_bad",
            "name": "QA Bad Volume",
            "category": "volume",
            "months": "1",
            "data_limit_gb": "0",
            "days": "30",
            "price": "1000",
            "emoji": "⚡",
            "sort_order": "98",
            "is_active": "1",
            "bot_only": "1",
        },
        HTTP_HOST="127.0.0.1",
    )
    check("پلن حجمی با حجم ۰ رد شد", not Plan.objects.filter(id="qa_r3_bad").exists())

    form_html = c.get("/falcon/plans/add/", HTTP_HOST="127.0.0.1").content.decode("utf-8")
    check("فرم ساخت پلن انتخاب نوع دارد", 'name="category"' in form_html and 'value="unlimited"' in form_html)
    check("فرم پلن رفتار نامحدود/حجمی دارد", "syncFields" in form_html and "gb.disabled = true" in form_html)
    Plan.objects.filter(id=pid).delete()

    # ── صفحه راهنما: دکمه افزودن مستقیم ──
    print("\n=== صفحه /s/ : دکمه افزودن مستقیم به برنامه VPN ===")
    try:
        post_json(
            f"{MARZ}/control/seed_user",
            {"username": f"falcon_{USER_ID}_ashkan", "data_limit": 5 * 1024**3, "days": 30},
        )
    except Exception as exc:
        check("ساخت کاربر آزمایشی در مرزبان قلابی", False, str(exc))

    Order.objects.filter(user_id=USER_ID, config_name="ashkan").delete()
    Order.objects.create(
        user_id=USER_ID,
        plan_name="plan_5g",
        amount=35000,
        payment_method="card",
        status="paid",
        config_name="ashkan",
        quantity=1,
        unit_price=35000,
        kind="service",
    )
    tok = token_for(f"falcon_{USER_ID}_ashkan")
    res = c.get(f"/s/{tok}/", HTTP_HOST="127.0.0.1")
    html = res.content.decode("utf-8")
    check("صفحه راهنما ۲۰۰ برگرداند", res.status_code == 200, str(res.status_code))
    check("لینک کانفیگ در صفحه هست", "vless://" in html)
    check("دکمه افزودن شناسه و data-link دارد", 'id="add-vpn-btn"' in html and 'data-link="vless://' in html)
    check("کلیک پیش‌فرض لینک لغو می‌شود", "ev.preventDefault()" in html)
    check("تشخیص مرورگر داخلی وجود دارد", "inApp" in html and "Telegram|Instagram" in html)
    check("در مرورگر داخلی لینک کپی می‌شود", "copyText(link)" in html and "Import from clipboard" in html)
    check("fallback بعد از باز نشدن برنامه هست", "برنامه VPN باز نشد" in html)
    check("راهنمای کپی در صفحه هست", "add-vpn-hint" in html)

    # ── قفل بررسی رسید در پنل ──
    print("\n=== پنل: تایید/رد یک‌باره سفارش ===")
    with connection.cursor() as cur:
        cur.execute("DELETE FROM wallet_transactions WHERE user_id = %s", [TEST_USER])
    BotUser.objects.filter(user_id=TEST_USER).delete()
    BotUser.objects.create(user_id=TEST_USER, username="qa_wallet", first_name="QA", wallet_balance=0)

    oid = Order.objects.create(
        user_id=TEST_USER,
        plan_name="topup",
        amount=100000,
        payment_method="card",
        status="awaiting_review",
        kind="topup",
        quantity=1,
        unit_price=100000,
    ).id
    Payment.objects.create(order_id=oid, payment_type="card", status="pending")

    res = c.post(f"/falcon/orders/{oid}/paid/", {"admin_note": "تایید اول"}, HTTP_HOST="127.0.0.1", follow=True)
    wallet = BotUser.objects.get(user_id=TEST_USER).wallet_balance
    with connection.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM wallet_transactions WHERE user_id = %s", [TEST_USER])
        tx_count = cur.fetchone()[0]
    check("تایید اول کیف پول را شارژ کرد", wallet == 100000, str(wallet))
    check("تایید اول فقط یک تراکنش ثبت کرد", tx_count == 1, str(tx_count))

    res = c.post(f"/falcon/orders/{oid}/paid/", {"admin_note": "تایید دوم"}, HTTP_HOST="127.0.0.1", follow=True)
    wallet2 = BotUser.objects.get(user_id=TEST_USER).wallet_balance
    with connection.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM wallet_transactions WHERE user_id = %s", [TEST_USER])
        tx_count2 = cur.fetchone()[0]
    body = res.content.decode("utf-8")
    check("تایید دوم کیف پول را دوباره شارژ نکرد", wallet2 == 100000, str(wallet2))
    check("تایید دوم تراکنش جدید نساخت", tx_count2 == 1, str(tx_count2))
    check("پیام «قبلاً بررسی شده» نمایش داده شد", "قبلاً بررسی شده" in body)

    oid2 = Order.objects.create(
        user_id=TEST_USER,
        plan_name="topup",
        amount=50000,
        payment_method="card",
        status="awaiting_review",
        kind="topup",
        quantity=1,
        unit_price=50000,
    ).id
    res = c.post(f"/falcon/orders/{oid2}/reject/", {"admin_note": "رد اول"}, HTTP_HOST="127.0.0.1", follow=True)
    check("رد اول وضعیت را failed کرد", Order.objects.get(id=oid2).status == "failed")
    res = c.post(f"/falcon/orders/{oid2}/reject/", {"admin_note": "رد دوم"}, HTTP_HOST="127.0.0.1", follow=True)
    body = res.content.decode("utf-8")
    check("رد دوم وضعیت را عوض نکرد", Order.objects.get(id=oid2).status == "failed")
    check("رد دوم پیام «قبلاً بررسی شده» داد", "قبلاً بررسی شده" in body)
    wallet3 = BotUser.objects.get(user_id=TEST_USER).wallet_balance
    check("رد سفارش کیف پول را تغییر نداد", wallet3 == 100000, str(wallet3))

    Order.objects.filter(id__in=[oid, oid2]).delete()
    Payment.objects.filter(order_id__in=[oid, oid2]).delete()
    BotUser.objects.filter(user_id=TEST_USER).delete()

    print("\n" + ("ALL ROUND-3 PANEL TESTS PASSED" if not FAILS else f"{len(FAILS)} FAILED: {FAILS}"))
    raise SystemExit(0 if not FAILS else 1)


if __name__ == "__main__":
    main()
