"""تست سرتاسری جریان‌های ربات روی شبیه‌ساز (بدون ویدیو).

استفاده: python scripts/sim/flow_test.py [trial|dashboard|buy|services|all]
"""
from __future__ import annotations

import json
import sys
import urllib.request

BASE = "http://127.0.0.1:8765"


def post(path: str, payload: dict | None = None) -> dict:
    data = json.dumps(payload or {}).encode("utf-8")
    req = urllib.request.Request(
        BASE + path, data=data, headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode("utf-8"))


def state() -> dict:
    with urllib.request.urlopen(BASE + "/api/state", timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


seen = 0


def show(result: dict, *, full: bool = False) -> None:
    global seen
    for ev in result.get("events", []):
        if ev["id"] <= seen:
            continue
        seen = ev["id"]
        text = ev.get("text") or ""
        if not full:
            text = text if len(text) <= 400 else text[:400] + "…"
        print(f"  [{ev['kind']}] {text}")
        markup = ev.get("markup") or {}
        for row in markup.get("rows", []):
            if markup.get("type") == "inline":
                print("        ⌨️ " + " | ".join(b["text"] for b in row))
            else:
                print("        ⌨️ " + " | ".join(row))
    print()


def step(path: str, payload: dict | None = None, *, full: bool = False) -> dict:
    print(f"— {path} {payload or ''}")
    result = post(path, payload)
    show(result, full=full)
    return result


def reset() -> None:
    global seen
    seen = 0
    post("/api/reset")

    post("/api/start").get("events", [])
    st = state()
    seen = max((e["id"] for e in st["events"]), default=0)


def flow_trial() -> None:
    print("\n===== تست رایگان =====")
    reset()
    step("/api/start")
    step("/api/send", {"text": "🎁 تست رایگان ۵۰۰ مگ"})
    step("/api/send", {"text": "🎁 تست رایگان ۵۰۰ مگ"})
    step("/api/invite", {"user_id": 704512777, "name": "سارا"})
    step("/api/callback", {"data": "trial:check"})


def flow_dashboard() -> None:
    print("\n===== داشبورد =====")
    reset()
    step("/api/start")
    step("/api/send", {"text": "📊 داشبورد من"})
    step("/api/callback", {"data": "dash:topup"})
    step("/api/callback", {"data": "dash:topup:200000"})
    step("/api/callback", {"data": "dash:topup:card:200000"})
    step("/api/send", {"text": "123456789"})
    step("/api/callback", {"data": "dash:tx"})
    step("/api/callback", {"data": "dash:home"})


def flow_buy() -> None:
    print("\n===== خرید سرویس =====")
    reset()
    step("/api/start")
    step("/api/send", {"text": "🛒 خرید سرویس"})
    step("/api/callback", {"data": "buy:cat:volume"})
    step("/api/callback", {"data": "buy:mon:volume:1"})
    step("/api/callback", {"data": "buy:plan:vol_50_1"})
    step("/api/callback", {"data": "buy:qty:2"})
    step("/api/send", {"text": "ashkan"})
    step("/api/callback", {"data": "pay:card"})
    print("\n--- نامحدود ---")
    step("/api/send", {"text": "🛒 خرید سرویس"})
    step("/api/callback", {"data": "buy:cat:unlimited"})
    step("/api/callback", {"data": "buy:mon:unlimited:3"})
    step("/api/callback", {"data": "buy:plan:unl_3"})
    step("/api/callback", {"data": "buy:qty:1"})
    step("/api/callback", {"data": "buy:name:random"})


def flow_services() -> None:
    print("\n===== سرویس های من =====")
    reset()
    step("/api/start")
    step("/api/send", {"text": "🎁 تست رایگان ۵۰۰ مگ"})
    step("/api/send", {"text": "🔗 سرویس های من"})
    username = "falcon_704512309_trial"
    step("/api/callback", {"data": f"svc:open:{username}"})
    step("/api/callback", {"data": f"svc:vol:{username}"})
    step("/api/callback", {"data": f"svc:days:{username}"})
    step("/api/callback", {"data": f"svc:guide:{username}"})
    step("/api/callback", {"data": f"svc:cfg:{username}"})
    step("/api/callback", {"data": f"svc:refresh:{username}"})
    step("/api/callback", {"data": f"svc:toggle:{username}"})
    step("/api/callback", {"data": f"svc:toggle:{username}"})
    step("/api/callback", {"data": f"svc:del:{username}"})
    step("/api/callback", {"data": f"svc:delok:{username}"})


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in {"trial", "all"}:
        flow_trial()
    if which in {"dashboard", "all"}:
        flow_dashboard()
    if which in {"buy", "all"}:
        flow_buy()
    if which in {"services", "all"}:
        flow_services()
