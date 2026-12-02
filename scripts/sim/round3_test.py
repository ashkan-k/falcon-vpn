"""تست سناریوی کامل راند ۳ — ده مورد اصلاحی ربات.

اجرا: python scripts/sim/round3_test.py
پیش‌نیاز: fake_marzban روی 8099 و server.py روی 8765 در حال اجرا باشند.
"""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:8765"
MARZ = "http://127.0.0.1:8099"
ROOT = Path(__file__).resolve().parents[2]
MARZ_STATE = ROOT / "scripts" / "sim" / "state" / "marzban.json"

FAILS: list[str] = []
USER_ID = 704512309
ADMIN_A = 999000111
ADMIN_B = 999000222
RLM = "\u200f"
LRI = "\u2066"
PDI = "\u2069"


def post(path: str, payload: dict | None = None, base: str = BASE) -> dict:
    data = json.dumps(payload or {}).encode("utf-8")
    req = urllib.request.Request(
        base + path, data=data, headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get(path: str, base: str = BASE) -> dict:
    with urllib.request.urlopen(base + path, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def state() -> dict:
    return get("/api/state")


def marzban_users() -> dict:
    try:
        return json.loads(MARZ_STATE.read_text(encoding="utf-8")).get("users", {})
    except Exception:
        return {}


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"{'✅' if ok else '❌'} {name}" + (f" — {detail}" if detail else ""))
    if not ok:
        FAILS.append(name)


def maxid() -> int:
    return max((e["id"] for e in state()["events"]), default=0)


def new_events(before: int) -> list[dict]:
    return [e for e in state()["events"] if e["id"] > before]


def bot_texts(events: list[dict]) -> list[dict]:
    return [e for e in events if e["kind"] in {"text", "photo"} and e.get("from") == "bot"]


def last_bot(events: list[dict]) -> dict:
    rows = bot_texts(events)
    return rows[-1] if rows else {}


def buttons(ev: dict) -> list[dict]:
    out = []
    for row in (ev.get("markup") or {}).get("rows", []):
        for b in row:
            out.append(b if isinstance(b, dict) else {"text": b})
    return out


def set_user(uid: int, username: str, first_name: str) -> None:
    post("/api/user", {"id": uid, "username": username, "first_name": first_name})


def orders() -> list[dict]:
    return get("/api/db?what=orders").get("orders", [])


def has_isolate(text: str) -> bool:
    return LRI in text or PDI in text


def main() -> None:
    print("=== 0) ریست کامل شبیه‌ساز ===")
    post("/api/reset")
    post("/api/start")
    set_user(USER_ID, "ashkan_m", "اشکان")
    check("ریست و شروع انجام شد", bool(state()["events"]))

    # ── مورد ۲: دکمه افزایش موجودی در کیف پول ──
    print("\n=== مورد ۲) دکمه «➕ افزایش موجودی» در بخش کیف پول ===")
    base = maxid()
    post("/api/send", {"text": "💰 کیف پول و دعوت"})
    ev = last_bot(new_events(base))
    labels = [b.get("text", "") for b in buttons(ev)]
    check("دکمه افزایش موجودی در کیف پول هست", "➕ افزایش موجودی" in labels, str(labels))
    check("دکمه تراکنش‌ها هم در کیف پول هست", "🧾 تراکنش های من" in labels, str(labels))
    check("متن کیف پول راست‌چین (RLM) است", ev.get("text", "").startswith(RLM))

    # ── مورد ۸: تراکنش‌های من ──
    print("\n=== مورد ۸) چیدمان «🧾 تراکنش های من» ===")
    post("/api/wallet", {"delta": 50000, "kind": "topup", "description": "شارژ آزمایشی کیف پول"})
    post("/api/wallet", {"delta": -20000, "kind": "purchase", "description": "خرید سرویس ۵ گیگ"})
    base = maxid()
    post("/api/callback", {"data": "dash:tx"})
    ev = last_bot(new_events(base))
    text = ev.get("text", "")
    check("موجودی فعلی در بالای تراکنش‌ها", "موجودی فعلی" in text)
    check("شماره‌گذاری تراکنش‌ها", "تراکنش ۱" in text and "تراکنش ۲" in text)
    check("نشانه افزایش/کاهش مبلغ", "➕" in text and "➖" in text)
    check("جداکننده بین تراکنش‌ها", "────────" in text)
    check("تاریخ/زمان تراکنش نمایش داده شد", "🕒" in text)
    check("تراکنش‌ها راست‌چین (RLM) هستند", text.startswith(RLM))
    check("از LTR isolate استفاده نشده", not has_isolate(text))

    # ── مورد ۹: پیام افزایش موجودی هم راست‌چین باشد ──
    print("\n=== مورد ۹) راست‌چینی پیام «موجودی شما افزایش یافت» ===")
    topup_id = post(
        "/api/create_order",
        {
            "user_id": USER_ID,
            "plan_name": "topup",
            "amount": 100000,
            "kind": "topup",
        },
    )["order_id"]
    base = maxid()
    post("/api/activate", {"order_id": topup_id})
    ev = last_bot(new_events(base))
    ttext = ev.get("text", "")
    check("پیام افزایش موجودی ارسال شد", "موجودی شما افزایش یافت" in ttext, ttext[:80])
    check("پیام افزایش موجودی راست‌چین (RLM) است", ttext.startswith(RLM))
    check("پیام افزایش موجودی isolate ندارد", not has_isolate(ttext))

    # ── مورد ۹: هم‌ترازی RTL داشبورد ──
    print("\n=== مورد ۹) راست‌چینی داشبورد و آیدی عددی ===")
    base = maxid()
    post("/api/send", {"text": "📊 داشبورد من"})
    ev = last_bot(new_events(base))
    text = ev.get("text", "")
    check("داشبورد با RLM شروع می‌شود", text.startswith(RLM))
    check("آیدی عددی داخل code آمده", f"<code>{USER_ID}</code>" in text, text[:90])
    check("آیدی انگلیسی داخل code آمده", "<code>@ashkan_m</code>" in text)
    check("هیچ LTR isolate در داشبورد نیست", not has_isolate(text))

    # ── ساخت سرویس تست ──
    print("\n=== ساخت سرویس تست برای موارد ۳/۴/۷ ===")
    post("/api/send", {"text": "🎁 تست رایگان ۵۰۰ مگ"})
    trial_user = f"falcon_{USER_ID}_trial"
    check("سرویس تست ساخته شد", trial_user in marzban_users(), trial_user)

    # ── مورد ۷: برچسب دکمه QR ──
    print("\n=== مورد ۷) برچسب دکمه QR کانفیگ ===")
    base = maxid()
    post("/api/callback", {"data": f"svc:open:{trial_user}"})
    ev = last_bot(new_events(base))
    all_labels = [b.get("text", "") for b in buttons(ev)]
    base = maxid()
    post("/api/callback", {"data": f"svc:refresh:{trial_user}"})
    ev = last_bot(new_events(base))
    all_labels += [b.get("text", "") for b in buttons(ev)]
    check("برچسب «📥 QR کانفیگ» درست است", "📥 QR کانفیگ" in all_labels, str(all_labels))
    check("عبارت غلط «و کانفیگ QR» حذف شده", not any("و کانفیگ" in t for t in all_labels))
    check("برچسب قدیمی «QR و کانفیگ» وجود ندارد", not any("QR و کانفیگ" in t for t in all_labels))

    # ── مورد ۴: حجم و روز به‌صورت پیام جدا ──
    print("\n=== مورد ۴) اطلاعات حجم و روز در پیام جداگانه ===")
    base = maxid()
    post("/api/callback", {"data": f"svc:vol:{trial_user}"})
    ev = last_bot(new_events(base))
    check("پیام جداگانه اطلاعات حجمی", "اطلاعات حجمی" in ev.get("text", ""))
    check("پیام حجم، ویرایش‌شده نیست", not ev.get("edited"))
    base = maxid()
    post("/api/callback", {"data": f"svc:days:{trial_user}"})
    ev = last_bot(new_events(base))
    check("پیام جداگانه روزهای باقی‌مانده", "روزهای باقی" in ev.get("text", ""))
    check("پیام روز، ویرایش‌شده نیست", not ev.get("edited"))

    # ── مورد ۳: پیام موفقیت جدا برای تاگل ──
    print("\n=== مورد ۳) پیام موفقیت جداگانه برای فعال/غیرفعال ===")
    base = maxid()
    post("/api/callback", {"data": f"svc:toggle:{trial_user}"})
    evs = new_events(base)
    edited = [e for e in evs if e.get("edited")]
    fresh = [e for e in bot_texts(evs) if not e.get("edited")]
    check("پیام جزئیات ویرایش شد", bool(edited))
    success = next((e for e in fresh if "عملیات موفق" in e.get("text", "")), None)
    check("پیام موفقیت جداگانه ارسال شد", bool(success), (success or {}).get("text", "")[:80])
    check("پیام موفقیت شامل زمان است", bool(success and "🕒" in success.get("text", "")))
    # برگرداندن به حالت فعال
    post("/api/callback", {"data": f"svc:toggle:{trial_user}"})

    # ── مورد ۵: چند کانفیگ، چند QR و همه لینک‌ها ──
    print("\n=== مورد ۵) خرید چند اشتراک: همه لینک‌ها + QR جدا ===")
    created = post(
        "/api/create_order",
        {
            "user_id": USER_ID,
            "plan_name": "plan_5g",
            "amount": 90000,
            "quantity": 2,
            "config_name": "ashkan",
            "unit_price": 45000,
        },
    )
    order5 = created["order_id"]
    base = maxid()
    post("/api/activate", {"order_id": order5})
    evs = new_events(base)
    photos = [e for e in evs if e["kind"] == "photo"]
    main_text = next(
        (e.get("text", "") for e in bot_texts(evs) if "سرویس‌های شما فعال شد" in e.get("text", "")),
        "",
    )
    qr_captions = [e.get("text", "") for e in photos if "QR کد" in e.get("text", "")]
    check("برای هر کانفیگ یک QR ارسال شد", len(photos) == 2, f"photos={len(photos)}")
    check("QR اول برچسب کانفیگ ۱ دارد", any("کانفیگ ۱" in c for c in qr_captions), str(qr_captions))
    check("QR دوم برچسب کانفیگ ۲ دارد", any("کانفیگ ۲" in c for c in qr_captions), str(qr_captions))
    check("هر دو یوزرنیم در متن آمده", "ashkan" in main_text and "ashkan2" in main_text)
    check("هر دو لینک vless در متن آمده", main_text.count("vless://") >= 2, str(main_text.count("vless://")))
    check("متن چندکانفیگ راست‌چین است", main_text.startswith(RLM))

    # ── مورد ۶: جلوگیری از نام تکراری و ورودی ناامن ──
    print("\n=== مورد ۶) نام تکراری و اعتبارسنجی امنیتی نام کانفیگ ===")
    before_count = len(orders())
    post(
        "/api/userdata",
        {"data": {"plan_key": "plan_5g", "quantity": 1, "awaiting_config_name": True}},
    )
    base = maxid()
    post("/api/send", {"text": "ashkan"})
    ev = last_bot(new_events(base))
    check("نام تکراری رد شد", "قبلاً استفاده شده" in ev.get("text", ""), ev.get("text", "")[:80])

    base = maxid()
    post("/api/send", {"text": "Bad Name!;drop"})
    ev = last_bot(new_events(base))
    check("نام نامعتبر/مشکوک رد شد", "فقط حروف انگلیسی" in ev.get("text", ""), ev.get("text", "")[:80])

    base = maxid()
    post("/api/send", {"text": "trial"})
    ev = last_bot(new_events(base))
    check("نام شروع‌شونده با trial رد شد", "فقط حروف انگلیسی" in ev.get("text", ""), ev.get("text", "")[:80])

    check("هیچ سفارش ناخواسته‌ای ساخته نشد", len(orders()) == before_count, f"{before_count} → {len(orders())}")

    # ── مورد ۱: بررسی رسید توسط ادمین + نوتیف ادمین دیگر + جلوگیری از دوباره ──
    print("\n=== مورد ۱) بررسی رسید: قفل، نوتیف ادمین دیگر، بدون دوباره ===")
    set_user(ADMIN_A, "admin_one", "ادمین یک")
    order1 = post(
        "/api/create_order",
        {
            "user_id": USER_ID,
            "plan_name": "plan_5g",
            "amount": 35000,
            "payment_method": "card",
        },
    )["order_id"]
    users_before = len(marzban_users())
    base = maxid()
    post("/api/callback", {"data": f"approve:{order1}"})
    evs = new_events(base)
    edited = [e for e in evs if e.get("edited")]
    approve_text = (edited[-1].get("text", "") if edited else "")
    check("سفارش تایید و فعال شد", "تایید و اشتراک فعال شد" in approve_text, approve_text[:90])
    check("نام ادمین در پیام تایید آمده", "admin_one" in approve_text)
    users_after = len(marzban_users())
    check("برای سفارش تاییدشده کانفیگ ساخته شد", users_after == users_before + 1, f"{users_before}→{users_after}")
    notif = [e for e in evs if e.get("to") == ADMIN_B]
    check("ادمین دیگر مطلع شد", bool(notif), str([e.get("text", "")[:40] for e in notif]))
    check(
        "نوتیف شامل شماره سفارش و نام ادمین است",
        any(f"#{order1}" in e.get("text", "") and "admin_one" in e.get("text", "") for e in notif),
    )

    base = maxid()
    post("/api/callback", {"data": f"approve:{order1}"})
    evs = new_events(base)
    toasts = [e for e in evs if e["kind"] == "toast"]
    check("تایید دوباره مسدود شد", any("قبلاً بررسی" in t.get("text", "") for t in toasts), str([t.get("text") for t in toasts]))
    check("کانفیگ اضافه‌ای ساخته نشد", len(marzban_users()) == users_after, f"{len(marzban_users())}")

    order2 = post(
        "/api/create_order",
        {
            "user_id": USER_ID,
            "plan_name": "plan_5g",
            "amount": 35000,
            "payment_method": "card",
        },
    )["order_id"]
    base = maxid()
    post("/api/callback", {"data": f"reject:{order2}"})
    evs = new_events(base)
    row = next((o for o in orders() if o["id"] == order2), {})
    check("سفارش رد شد", row.get("status") == "failed", str(row.get("status")))
    notif = [e for e in evs if e.get("to") == ADMIN_B]
    check("رد سفارش به ادمین دیگر اطلاع داده شد", any(f"#{order2}" in e.get("text", "") for e in notif))
    base = maxid()
    post("/api/callback", {"data": f"reject:{order2}"})
    evs = new_events(base)
    toasts = [e for e in evs if e["kind"] == "toast"]
    check("رد دوباره مسدود شد", any("قبلاً بررسی" in t.get("text", "") for t in toasts))

    print("\n" + ("🎉 همه تست‌های راند ۳ پاس شد" if not FAILS else f"⚠️ {len(FAILS)} تست ناموفق: {FAILS}"))
    raise SystemExit(0 if not FAILS else 1)


if __name__ == "__main__":
    main()
