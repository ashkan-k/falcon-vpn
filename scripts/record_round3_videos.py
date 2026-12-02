"""ضبط ویدیوی واقعی هر تسک راند ۳ از رابط شبیه‌ساز تلگرام.

پیش‌نیاز:
    - scripts/sim/fake_marzban.py روی 8099
    - scripts/sim/server.py روی 8765
    - falconvpn_admin runserver روی 8010 (برای ویدیوی صفحه /s/)

اجرا:
    falconvpn_admin\\.venv\\Scripts\\python.exe scripts/record_round3_videos.py
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import shutil
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "videos"
SHOTS = ROOT / "docs" / "shots" / "round3"
TMP = ROOT / "docs" / "videos" / "_raw_r3"
BASE = "http://127.0.0.1:8765"
GUIDE_BASE = "http://127.0.0.1:8010"
GUIDE_SECRET = "falcon-guide-dev-secret"
TELEGRAM_UA = (
    "Mozilla/5.0 (Linux; Android 13; SM-G991B) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36 Telegram/10.5"
)

# task_id: (flow, steps, filename, guide?)
TASKS: list[tuple[str, str, int, str, bool]] = [
    ("01", "admin", 9, "task-01-admin-review.webm", False),
    ("02", "wallet", 2, "task-02-wallet-topup-button.webm", False),
    ("03", "toggle", 6, "task-03-toggle-success-message.webm", False),
    ("04", "volume_days", 6, "task-04-volume-days-separate.webm", False),
    ("05", "multiconfig", 3, "task-05-multi-config-qr.webm", False),
    ("06", "secure_name", 8, "task-06-config-name-security.webm", False),
    ("07", "qr_label", 5, "task-07-qr-label.webm", False),
    ("08", "transactions", 4, "task-08-transactions-ui.webm", False),
    ("09", "rtl", 2, "task-09-rtl-alignment.webm", False),
    ("10", "guide", 6, "task-10-vpn-deeplink.webm", True),
]


def guide_token(username: str) -> str:
    payload = base64.urlsafe_b64encode(username.encode()).decode().rstrip("=")
    sig = hmac.new(
        GUIDE_SECRET.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256
    ).hexdigest()[:20]
    return f"{payload}.{sig}"


def sim_post(path: str, payload: dict | None = None) -> dict:
    data = json.dumps(payload or {}).encode("utf-8")
    req = urllib.request.Request(
        BASE + path, data=data, headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        return json.loads(resp.read().decode("utf-8"))


def seed_trial_service() -> None:
    """کاربر تست را در مرزبان قلابی می‌سازد تا صفحه /s/ لینک واقعی داشته باشد."""
    data = json.dumps(
        {
            "username": "falcon_704512309_trial",
            "data_limit": 500 * 1024**2,
            "days": 3,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "http://127.0.0.1:8099/control/seed_user",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        resp.read()
    time.sleep(0.5)


def record(browser, task_id: str, flow: str, steps: int, filename: str, guide: bool) -> Path:
    raw_dir = TMP / task_id
    if raw_dir.exists():
        shutil.rmtree(raw_dir, ignore_errors=True)
    raw_dir.mkdir(parents=True, exist_ok=True)
    ctx = browser.new_context(
        viewport={"width": 1280, "height": 900},
        record_video_dir=str(raw_dir),
        record_video_size={"width": 1280, "height": 900},
        user_agent=TELEGRAM_UA,
        locale="fa-IR",
    )
    page = ctx.new_page()
    if guide:
        # صفحه واقعی راهنما را مستقیم باز می‌کنیم تا وابسته به ریدایرکت شبیه‌ساز نباشد
        seed_trial_service()
        guide_url = f"{GUIDE_BASE}/s/{guide_token('falcon_704512309_trial')}/"
        print(f"   guide url: {guide_url}")
        page.goto(guide_url, wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
    else:
        page.goto(f"{BASE}/?flow={flow}", wait_until="domcontentloaded")
        wait_ms = 2500 + steps * 1250
        page.wait_for_timeout(wait_ms)

    if guide:
        page.wait_for_selector("#add-vpn-btn", timeout=20000)
        page.click("#add-vpn-btn")
        page.wait_for_timeout(3200)
        try:
            hint = page.inner_text("#add-vpn-hint")
        except Exception:
            hint = ""
        print(f"   guide hint: {hint[:80]}")

    SHOTS.mkdir(parents=True, exist_ok=True)
    shot = SHOTS / f"task-{task_id}.png"
    try:
        page.screenshot(path=str(shot), full_page=False)
    except Exception:
        pass

    video = page.video
    ctx.close()
    produced = None
    for candidate in sorted(raw_dir.glob("*.webm"), key=lambda p: p.stat().st_mtime):
        produced = candidate
    if produced is None and video is not None:
        try:
            produced = Path(video.path())
        except Exception:
            produced = None
    if produced is None:
        raise RuntimeError(f"ویدیویی برای تسک {task_id} ساخته نشد")
    OUT.mkdir(parents=True, exist_ok=True)
    dest = OUT / filename
    shutil.copy2(produced, dest)
    return dest


def main() -> None:
    TMP.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    only = {a.zfill(2) for a in sys.argv[1:] if a.strip().isdigit()}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for task_id, flow, steps, filename, guide in TASKS:
            if only and task_id not in only:
                continue
            started = time.time()
            print(f"▶ recording task {task_id} ({flow}) ...", flush=True)
            dest = record(browser, task_id, flow, steps, filename, guide)
            size = dest.stat().st_size
            print(f"✅ {dest.name} · {size/1024:.0f} KB · {time.time()-started:.0f}s", flush=True)
        browser.close()
    print("done")


if __name__ == "__main__":
    main()
