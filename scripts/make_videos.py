"""Record the three demo videos (headless Chromium, nothing of the desktop is captured).

    python scripts/make_videos.py

Output: reports/videos/task1-qr-order.mp4, task2-panel-login.mp4, task3-notifications.mp4
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
VENV_ADMIN = ROOT / "falconvpn_admin" / ".venv" / "Scripts" / "python.exe"
VENV_BOT = ROOT / "falconvpn_bot" / ".venv" / "Scripts" / "python.exe"
OUT = ROOT / "reports" / "videos"
RAW = ROOT / "reports" / "videos" / "_raw"
PORT = 8765

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

TASKS: dict[str, dict] = {
    "1": {
        "title": "تسک ۱ — ترتیب ارسال: اول QR، بعد متن کانفیگ",
        "command": [str(VENV_BOT), "-m", "pytest", "tests/test_activation_order.py", "-v", "--no-header"],
        "cwd": ROOT / "falconvpn_bot",
        "footer": "نتیجه: ترتیب ارسال در تست‌ها و در پیش‌نمایش پیام‌ها تایید شد.",
    },
    "3": {
        "title": "تسک ۳ — اعلان‌ها برای هر دو اکانت",
        "command": [str(VENV_ADMIN), "scripts/live_notify_test.py"],
        "cwd": ROOT,
        "footer": "نتیجه: هر اعلان به @amir9258 و @ashkan_k81 ارسال می‌شود.",
    },
}

STATE: dict[str, dict] = {}


def run_task(key: str) -> None:
    task = TASKS[key]
    state = STATE.setdefault(key, {"lines": [], "done": False, "code": None})
    state.update({"lines": [], "done": False, "code": None})
    proc = subprocess.Popen(
        task["command"],
        cwd=str(task["cwd"]),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8", "PIP_USER": "0"},
    )
    assert proc.stdout is not None
    for line in proc.stdout:
        state["lines"].append(line.rstrip("\n"))
    proc.wait()
    state["code"] = proc.returncode
    state["done"] = True


PAGE_HTML = """<!doctype html>
<html lang="fa" dir="rtl"><head><meta charset="utf-8">
<title>Falcon Demo</title>
<style>
  :root { color-scheme: dark; }
  body { margin:0; background:#0d1117; color:#e6edf3;
         font-family: "Segoe UI", Tahoma, sans-serif; }
  header { padding:18px 28px; background:#161b22; border-bottom:1px solid #30363d; }
  h1 { margin:0; font-size:20px; font-weight:600; }
  .sub { color:#8b949e; font-size:13px; margin-top:6px; }
  main { display:grid; grid-template-columns: 1.15fr 1fr; gap:18px; padding:18px 28px; }
  .pane { background:#010409; border:1px solid #30363d; border-radius:10px; overflow:hidden; }
  .pane h2 { margin:0; padding:10px 14px; font-size:13px; color:#8b949e;
             background:#161b22; border-bottom:1px solid #30363d; font-weight:600; }
  pre { margin:0; padding:14px; font-size:12.5px; line-height:1.55; white-space:pre-wrap;
        font-family: Consolas, "Courier New", monospace; max-height:430px; overflow:auto; }
  .ok { color:#3fb950; } .bad { color:#f85149; } .dim { color:#8b949e; }
  #chat { padding:14px; display:flex; flex-direction:column; gap:12px; max-height:430px; overflow:auto; }
  .bubble { background:#1f2b3a; border-radius:12px; padding:10px 12px; max-width:92%;
            border:1px solid #2d3b4d; font-size:12.5px; line-height:1.6; white-space:pre-wrap; }
  .bubble.photo img { width:150px; height:150px; display:block; margin:0 auto 8px; image-rendering:pixelated; }
  .bubble .cap { color:#a9b6c6; font-size:12px; white-space:pre-wrap; }
  .badge { display:inline-block; margin-inline-start:8px; font-size:11px; padding:2px 8px;
           border-radius:999px; background:#1f6feb33; color:#58a6ff; border:1px solid #1f6feb66; }
  footer { padding:12px 28px 24px; color:#8b949e; font-size:13px; }
  .banner { margin:0 28px 8px; padding:12px 16px; border-radius:10px; font-weight:600; font-size:15px;
            background:#23863622; border:1px solid #238636; color:#3fb950; display:none; }
</style></head><body>
<header><h1>__TITLE__</h1><div class="sub">Falcon VPN — اجرای واقعی تست روی همین سیستم</div></header>
<div class="banner" id="banner">__FOOTER__</div>
<main>
  <section class="pane"><h2>خروجی تست (زنده)</h2><pre id="log"><span class="dim">در حال اجرا…</span></pre></section>
  <section class="pane"><h2>__RIGHT_TITLE__</h2><div id="chat"><span class="dim" style="padding:6px">در انتظار نتیجه…</span></div></section>
</main>
<footer id="footer"></footer>
<script>
const KEY = "__KEY__";
let pos = 0;
async function start() {
  await fetch("/run/" + KEY);
}
async function poll() {
  const r = await fetch("/state/" + KEY + "?pos=" + pos);
  const data = await r.json();
  const log = document.getElementById("log");
  if (pos === 0) log.innerHTML = "";
  for (const line of data.lines) {
    const span = document.createElement("div");
    span.textContent = line;
    if (line.includes("PASSED") || line.includes("passed") || line.includes("ok=True") || line.includes("RESULT: 2/2")) span.className = "ok";
    if (line.includes("FAILED") || line.includes("FAIL") || line.includes("error")) span.className = "bad";
    log.appendChild(span);
  }
  pos = data.total;
  log.scrollTop = log.scrollHeight;
  if (data.done) {
    const banner = document.getElementById("banner");
    banner.style.display = "block";
    if (data.code !== 0) {
      banner.style.background = "#f8514922";
      banner.style.borderColor = "#f85149";
      banner.style.color = "#f85149";
      banner.textContent = "اجرا با خطا تمام شد (exit " + data.code + ")";
    }
    document.body.dataset.done = "1";
    if (KEY === "1") await showChat();
    if (KEY === "3") showRecipients(data.lines);
    return;
  }
  setTimeout(poll, 250);
}
async function showRecipients(lines) {
  const chat = document.getElementById("chat");
  chat.innerHTML = "";
  const rows = lines.filter(l => l.includes("chat_id="));
  for (const line of rows) {
    const div = document.createElement("div");
    div.className = "bubble";
    div.textContent = line.trim();
    if (line.includes("ok=True")) div.style.borderColor = "#238636";
    chat.appendChild(div);
    await new Promise(res => setTimeout(res, 700));
  }
  const done = lines.find(l => l.includes("RESULT:"));
  if (done) {
    const div = document.createElement("div");
    div.className = "bubble";
    div.style.borderColor = "#238636";
    div.textContent = done.trim();
    chat.appendChild(div);
  }
}
async function showChat() {
  const r = await fetch("/payloads");
  const p = await r.json();
  const chat = document.getElementById("chat");
  chat.innerHTML = "";
  for (const call of p.calls) {
    const div = document.createElement("div");
    if (call.kind === "photo") {
      div.className = "bubble photo";
      const img = document.createElement("img");
      img.src = "data:image/png;base64," + (call.png_b64 || p.qr_png_b64);
      div.appendChild(img);
      const cap = document.createElement("div");
      cap.className = "cap";
      cap.textContent = call.caption.replace(/<[^>]+>/g, "");
      div.appendChild(cap);
      const badge = document.createElement("span");
      badge.className = "badge";
      badge.textContent = "ارسال ۱ — عکس QR";
      div.appendChild(badge);
    } else {
      div.className = "bubble";
      const body = document.createElement("div");
      body.textContent = call.text.replace(/<\\/?b>/g, "").replace(/<[^>]+>/g, "");
      div.appendChild(body);
      const badge = document.createElement("span");
      badge.className = "badge";
      badge.textContent = "ارسال ۲ — متن کانفیگ";
      div.appendChild(badge);
    }
    chat.appendChild(div);
    await new Promise(res => setTimeout(res, 700));
  }
  chat.scrollTop = 0;
}
start();
poll();
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args) -> None:  # silence
        pass

    def _send(self, code: int, body: bytes, ctype: str = "text/html; charset=utf-8") -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path in ("/video1", "/video3"):
            key = path[-1]
            task = TASKS[key]
            html = (PAGE_HTML
                    .replace("__TITLE__", task["title"])
                    .replace("__FOOTER__", task["footer"])
                    .replace("__KEY__", key)
                    .replace("__RIGHT_TITLE__", "پیش‌نمایش پیام‌های ارسالی" if key == "1" else "گیرندگان اعلان"))
            self._send(200, html.encode("utf-8"))
            return

        if path.startswith("/run/"):
            key = path.split("/")[-1]
            if key in TASKS and not STATE.get(key, {}).get("done"):
                threading.Thread(target=run_task, args=(key,), daemon=True).start()
            self._send(200, b"{}", "application/json")
            return

        if path.startswith("/state/"):
            key = path.split("/")[-1]
            state = STATE.get(key, {"lines": [], "done": False, "total": 0})
            pos = int(re.search(r"pos=(\d+)", self.path).group(1)) if "pos=" in self.path else 0
            lines = state.get("lines", [])
            body = json.dumps({
                "lines": lines[pos:],
                "total": len(lines),
                "done": state.get("done", False),
                "code": state.get("code"),
            })
            self._send(200, body.encode("utf-8"), "application/json")
            return

        if path == "/payloads":
            data = (ROOT / "reports" / "task1_payloads.json").read_bytes()
            self._send(200, data, "application/json")
            return

        self._send(404, b"not found")


def record_runner_video(key: str, out_name: str) -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(
            viewport={"width": 1280, "height": 760},
            record_video_dir=str(RAW / key),
            record_video_size={"width": 1280, "height": 760},
        )
        page = context.new_page()
        page.goto(f"http://127.0.0.1:{PORT}/video{key}")
        page.wait_for_selector("body[data-done='1']", timeout=120000)
        page.wait_for_timeout(2500)
        video = page.video
        context.close()
        browser.close()
        if video is not None:
            shutil.move(video.path(), str(RAW / out_name))
        print("recorded", out_name)


def record_panel_video(candidates: list[dict], out_name: str) -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(
            viewport={"width": 1280, "height": 760},
            record_video_dir=str(RAW / "panel"),
            record_video_size={"width": 1280, "height": 760},
        )
        page = context.new_page()

        logged_in = False
        for cand in candidates:
            page.goto(cand["login_url"], wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(1200)
            page.fill("input[name='username']", cand["username"])
            page.fill("input[name='password']", cand["password"])
            page.click("button[type='submit'], input[type='submit']")
            page.wait_for_timeout(2500)
            body = page.inner_text("body")
            if "dashboard" in page.url or "داشبورد" in body:
                logged_in = True
                print(f"logged in as {cand['username']} on {cand['login_url']}")
                break

        if not logged_in:
            raise SystemExit("login failed for every candidate")

        page.wait_for_timeout(1500)
        for suffix in ("users/", "orders/", "accounting/"):
            page.goto(page.url.split("/falcon/")[0] + "/falcon/" + suffix,
                      wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(1600)

        video = page.video
        context.close()
        browser.close()
        if video is not None:
            shutil.move(video.path(), str(RAW / out_name))
        print("recorded", out_name)


def to_mp4(src: Path) -> Path:
    dst = src.with_suffix(".mp4")
    ffmpeg = shutil.which("ffmpeg") or "ffmpeg"
    subprocess.run(
        [ffmpeg, "-y", "-loglevel", "error", "-i", str(src),
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "26", "-movflags", "+faststart", str(dst)],
        check=True,
    )
    src.unlink(missing_ok=True)
    return dst


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    for stale in RAW.glob("**/*"):
        if stale.is_file():
            stale.unlink()

    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    time.sleep(1)

    try:
        only = sys.argv[1] if len(sys.argv) > 1 else "all"
        if only in ("all", "1"):
            record_runner_video("1", "task1-qr-order.webm")
        if only in ("all", "3"):
            record_runner_video("3", "task3-notifications.webm")

        if only in ("all", "2"):
            creds = [{
                "login_url": os.getenv("FALCON_PANEL_URL", "https://ashkanmasoumian.com/falcon/login/"),
                "username": os.getenv("FALCON_PANEL_USER", ""),
                "password": os.getenv("FALCON_PANEL_PASSWORD", ""),
            }]
            if not creds[0]["username"] or not creds[0]["password"]:
                print("skip task2 video: set FALCON_PANEL_USER / FALCON_PANEL_PASSWORD")
            else:
                record_panel_video(creds, "task2-panel-login.webm")
    finally:
        server.shutdown()

    for raw in sorted(RAW.glob("**/*.webm")):
        final = to_mp4(raw)
        target = OUT / final.name
        shutil.move(str(final), str(target))
        print("wrote", target.relative_to(ROOT))

    shutil.rmtree(RAW, ignore_errors=True)


if __name__ == "__main__":
    main()
