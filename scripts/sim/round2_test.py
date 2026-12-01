"""تست تغییرات راند ۲: راهنمای URL، تگل سرویس، قفل حذف trial، رفرش لینک، کامندها.

استفاده: python scripts/sim/round2_test.py
"""
from __future__ import annotations

import json
import re
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:8765"
MARZ = "http://127.0.0.1:8099"

FAILS: list[str] = []


def post(path: str, payload: dict | None = None, base: str = BASE) -> dict:
    data = json.dumps(payload or {}).encode("utf-8")
    req = urllib.request.Request(
        base + path, data=data, headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        return json.loads(resp.read().decode("utf-8"))


def state() -> dict:
    with urllib.request.urlopen(BASE + "/api/state", timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"{'✅' if ok else '❌'} {name}" + (f" — {detail}" if detail else ""))
    if not ok:
        FAILS.append(name)


def new_events(before: int) -> list[dict]:
    return [e for e in state()["events"] if e["id"] > before]


def maxid() -> int:
    return max((e["id"] for e in state()["events"]), default=0)


def last_text(events: list[dict]) -> str:
    texts = [e for e in events if e["kind"] in {"text", "photo", "toast"}]
    return texts[-1]["text"] if texts else ""


def buttons(ev: dict) -> list[dict]:
    out = []
    for row in (ev.get("markup") or {}).get("rows", []):
        for b in row:
            out.append(b if isinstance(b, dict) else {"text": b})
    return out


def main() -> None:
    print("=== 0) ریست و ساخت سرویس تست ===")
    post("/api/reset")
    post("/api/start")
    post("/api/send", {"text": "🎁 تست رایگان ۵۰۰ مگ"})
    trial = "falcon_704512309_trial"
    post("/api/send", {"text": "🔗 سرویس های من"})

    print("\n=== 1) راهنمای اتصال = دکمه URL ===")
    base = maxid()
    evs = new_events(base)
    if not evs:
        post("/api/callback", {"data": f"svc:open:{trial}"})
        evs = new_events(base)
    post("/api/callback", {"data": f"svc:open:{trial}"})
    base = maxid()
    post("/api/callback", {"data": f"svc:open:{trial}"})
    evs = new_events(base)
    detail = next((e for e in reversed(evs) if e["kind"] == "text"), None)
    guide = None
    if detail:
        for b in buttons(detail):
            if "راهنما" in b.get("text", ""):
                guide = b
    check("دکمه راهنما دکمه URL است", bool(guide and guide.get("url")), (guide or {}).get("url", ""))
    check(
        "لینک راهنما به مسیر /s/ اشاره می‌کند",
        bool(guide and "/s/" in str(guide.get("url", ""))),
        (guide or {}).get("url", ""),
    )

    print("\n=== 2) سرویس trial: دکمه حذف نباید باشد ===")
    labels = [b.get("text", "") for b in buttons(detail)] if detail else []
    check("دکمه حذف در سرویس تست پنهان است", not any("حذف" in t for t in labels), str(labels))
    check("یادداشت تست در متن هست", "تست رایگان" in (detail or {}).get("text", ""))

    print("\n=== 3) حذف مستقیم trial با callback (باید بلاک شود) ===")
    base = maxid()
    post("/api/callback", {"data": f"svc:del:{trial}"})
    post("/api/callback", {"data": f"svc:delok:{trial}"})
    evs = new_events(base)
    toasts = [e for e in evs if e["kind"] == "toast"]
    marz_state = json.loads(
        (Path(__file__).resolve().parent / "state" / "marzban.json").read_text(encoding="utf-8")
    )
    still_there = trial in marz_state.get("users", {})
    check("هشدار «قابل حذف نیست» نمایش داده شد", any("قابل حذف نیست" in t.get("text", "") for t in toasts),
          (toasts[-1]["text"] if toasts else ""))
    check("سرویس trial روی مرزبان باقی ماند", still_there)

    print("\n=== 4) غیرفعال‌سازی: ماندن روی صفحه سرویس ===")
    base = maxid()
    post("/api/callback", {"data": f"svc:toggle:{trial}"})
    evs = new_events(base)
    edited = [e for e in evs if e.get("edited")]
    toasts = [e for e in evs if e["kind"] == "toast"]
    toggle_ev = (edited or evs or [{}])[-1]
    toggle_text = toggle_ev.get("text", "")
    t_buttons = buttons(toggle_ev) if edited else []
    check("پیام سرویس در جا ویرایش شد (برنگشت به لیست)", bool(edited), f"edited={len(edited)}")
    check("توست کوتاه وضعیت داریم", bool(toasts), toasts[-1]["text"] if toasts else "—")
    check("متن توضیح غیرفعال‌شدن دارد", "غیرفعال" in toggle_text, toggle_text[:120].replace("\n", " / "))
    check(
        "دکمه «فعال سازی موقت» در بالای کیبورد و اول لیست است",
        bool(t_buttons) and "فعال سازی" in t_buttons[0].get("text", ""),
        str([b.get("text") for b in t_buttons][:2]),
    )
    check("وضعیت «غیرفعال» در متن نمایش داده شد", "غیرفعال" in toggle_text)

    print("\n=== 5) فعال‌سازی مجدد ===")
    base = maxid()
    post("/api/callback", {"data": f"svc:toggle:{trial}"})
    evs = new_events(base)
    edited = [e for e in evs if e.get("edited")]
    t = (edited or evs or [{"text": ""}])[-1].get("text", "")
    check("پیام در جا ویرایش شد", bool(edited))
    check("متن «فعال شد» دارد", "فعال" in t and "غیرفعال" not in t.split("وضعیت")[-1][:40], t[:120].replace("\n", " / "))

    print("\n=== 6) بروزرسانی و دریافت لینک جدید واقعاً لینک تازه می‌دهد ===")
    old_host = "de1.falcon-demo.net"
    new_host = "de9.falcon-demo.net"
    post("/control/host", {"host": old_host, "sni": "cdn.falcon-demo.net"}, base=MARZ)
    base = maxid()
    post("/api/callback", {"data": f"svc:refresh:{trial}"})
    evs = new_events(base)
    txt1 = last_text(evs)
    check("لینک اولیه دامنه قدیمی را دارد", old_host in txt1, [ln for ln in txt1.split("\n") if "vless" in ln][:1])
    check("زمان دریافت لینک ثبت شد", "زمان دریافت" in txt1)

    # دامنه‌ی مرزبان قلابی را عوض می‌کنیم: سرور لینک جدید تولید می‌کند
    post("/control/host", {"host": new_host, "sni": "cdn9.falcon-demo.net"}, base=MARZ)
    base = maxid()
    post("/api/callback", {"data": f"svc:refresh:{trial}"})
    evs = new_events(base)
    txt2 = last_text(evs)
    check("بعد از بروزرسانی، دامنه جدید در لینک هست", new_host in txt2,
          [ln for ln in txt2.split("\n") if "vless" in ln][:1])
    check("لینک جدید با لینک قبلی فرق دارد", txt1 != txt2)
    check("SNI جدید هم آمده", "cdn9.falcon-demo.net" in txt2)
    ts = re.findall(r"\d{4}/\d{2}/\d{2} \d{2}:\d{2}", txt2)
    check("زمان دریافت به شمسی و چپ‌به‌راست است", bool(ts), str(ts))
    post("/control/host", {"host": old_host, "sni": "cdn.falcon-demo.net"}, base=MARZ)

    print("\n=== 7) کامندهای ربات ===")
    cmds = state().get("commands", [])
    names = [c["command"] for c in cmds]
    check("لیست کامندها ثبت شد", bool(cmds), ", ".join(names))
    check("/start در لیست هست", "start" in names)
    check("توضیح فارسی دارد", all(c["description"] for c in cmds), str(cmds[:2]))

    print("\n=== 8) /start همیشه کار کند ===")
    base = maxid()
    post("/api/start")
    evs = new_events(base)
    check("پاسخ /start آمد", any(e["kind"] in {"text", "photo"} for e in evs), str(len(evs)) + " event")

    print("\n=== 9) /help و /services به‌عنوان کامند ===")
    for cmd in ("help", "services"):
        base = maxid()
        post("/api/send", {"text": f"/{cmd}"})
        evs = new_events(base)
        check(f"/{cmd} پاسخ داد", any(e["kind"] in {"text", "photo"} for e in evs))

    print("\n" + ("🎉 همه تست‌ها پاس شد" if not FAILS else f"⚠️ {len(FAILS)} تست ناموفق: {FAILS}"))


if __name__ == "__main__":
    main()
