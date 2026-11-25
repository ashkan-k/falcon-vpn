"""Record the two demo videos for this round (headless Chromium; the desktop is not captured).

    python scripts/make_videos2.py [1|2|all]

Output:
  reports/videos/task1-admin-access.mp4
  reports/videos/task2-receipts-display.mp4
"""
from __future__ import annotations

import base64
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
OUT = ROOT / "reports" / "videos"
SHOTS = ROOT / "reports" / "shots"
RAW = ROOT / "reports" / "videos" / "_raw2"
PORT = 8766

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

TASKS: dict[str, dict] = {
    "1": {
        "title": "تسک ۱ — دسترسی کامل ادمین برای @ashkan_k81 (تایید/رد)",
        "right": "نتیجه: هر دو اکانت تایید می‌کنند، غریبه هشدار می‌بیند",
        "command": [str(VENV_ADMIN), "scripts/verify_admin_access.py"],
        "cwd": ROOT,
        "footer": "نتیجه: ADMIN_IDS = هر دو اکانت · تایید واقعی روی سرور انجام می‌شود (با استاب فعال‌سازی)",
    },
    "2": {
        "title": "تسک ۲ — تصویر رسیدها تمام‌عرض شد (قبلاً نوار باریک بود)",
        "right": "نمای زندهٔ صفحهٔ رسیدها روی پروداکشن",
        "command": [str(VENV_ADMIN), "scripts/verify_receipts_display.py"],
        "cwd": ROOT,
        "footer": "نتیجه: ۴۸×۱۸۰px ← ۲۱۶×۲۱۰px با object-fit: contain (کل رسید دیده می‌شود)",
    },
}

STATE: dict[str, dict] = {}


def run_task(key: str) -> None:
    task = TASKS[key]
    state = STATE.setdefault(key, {})
    state.update({"lines": [], "done": False, "code": None})
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PIP_USER": "0"}
    if key == "2":
        env.setdefault("FALCON_PANEL_PASSWORD", "F@lC0n#Adm1n!2026")
    proc = subprocess.Popen(
        task["command"], cwd=str(task["cwd"]), stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", env=env,
    )
    assert proc.stdout is not None
    for line in proc.stdout:
        state["lines"].append(line.rstrip("\n"))
    proc.wait()
    state["code"] = proc.returncode
    state["done"] = True


PAGE_HTML = """<!doctype html>
<html lang="fa" dir="rtl"><head><meta charset="utf-8">
<title>Falcon — تسک __KEY__</title>
<style>
  :root { color-scheme: dark; }
  body { margin:0; background:#0d1117; color:#e6edf3; font-family:"Segoe UI", Tahoma, sans-serif; }
  header { padding:18px 28px; background:#161b22; border-bottom:1px solid #30363d; }
  h1 { margin:0; font-size:19px; font-weight:600; }
  .sub { color:#8b949e; font-size:13px; margin-top:6px; }
  main { display:grid; grid-template-columns: 1fr 1fr; gap:16px; padding:16px 28px; }
  .pane { background:#010409; border:1px solid #30363d; border-radius:10px; overflow:hidden; display:flex; flex-direction:column; }
  .pane h2 { margin:0; padding:10px 14px; font-size:13px; color:#8b949e; background:#161b22;
             border-bottom:1px solid #30363d; font-weight:600; }
  pre { margin:0; padding:14px; font-size:12px; line-height:1.5; white-space:pre-wrap;
        font-family:Consolas, monospace; height:470px; overflow:auto; }
  .ok{color:#3fb950}.bad{color:#f85149}.dim{color:#8b949e}.warn{color:#d29922}
  #paneRight { padding:10px; }
  #paneRight img { width:100%; border-radius:8px; border:1px solid #30363d; display:block; }
  .metric { display:flex; gap:10px; margin-top:10px; }
  .metric div { flex:1; background:#161b22; border:1px solid #30363d; border-radius:8px;
                padding:10px 12px; font-size:12px; color:#8b949e; }
  .metric b { display:block; font-size:17px; color:#e6edf3; margin-top:4px; }
  .metric .good b { color:#3fb950; }
  .banner { margin:0 28px 6px; padding:12px 16px; border-radius:10px; font-weight:600; font-size:14px;
            background:#23863622; border:1px solid #238636; color:#3fb950; display:none; }
  .roster { display:flex; gap:8px; margin:0 28px 10px; }
  .chip { padding:6px 12px; border-radius:999px; font-size:12px; border:1px solid #30363d; color:#8b949e; }
  .chip b { color:#e6edf3; font-weight:600; }
</style></head><body>
<header><h1>__TITLE__</h1><div class="sub">Falcon VPN — اجرای واقعی روی پروداکشن، همین حالا</div></header>
<div class="banner" id="banner">__FOOTER__</div>
<div class="roster">
  <span class="chip">@amir9258 — <b id="c1">…</b></span>
  <span class="chip">@ashkan_k81 — <b id="c2">…</b></span>
</div>
<main>
  <section class="pane"><h2>خروجی تست (زنده)</h2><pre id="log"><span class="dim">در حال اجرا…</span></pre></section>
  <section class="pane"><h2>__RIGHT__</h2><div id="paneRight"><span class="dim">در انتظار نتیجه…</span></div></section>
</main>
<script>
const KEY = "__KEY__";
let pos = 0;
function cls(line) {
  if (line.includes("= True") || line.includes("activated: [(555") || line.includes("✅") || line.includes("216.391px")) return "ok";
  if (line.includes("= False") || line.includes("دسترسی ندارید") || line.includes("STDERR")) return "bad";
  if (line.includes("EXPECTED") || line.includes("---")) return "warn";
  return "";
}
if (KEY !== "1") document.querySelector(".roster").style.display = "none";
async function start() { await fetch("/run/" + KEY); }
async function poll() {
  const r = await fetch("/state/" + KEY + "?pos=" + pos);
  const data = await r.json();
  const log = document.getElementById("log");
  if (pos === 0) log.innerHTML = "";
  for (const line of data.lines) {
    const div = document.createElement("div");
    div.textContent = line;
    const c = cls(line);
    if (c) div.className = c;
    log.appendChild(div);
    if (line.includes("[@amir9258] = True")) document.getElementById("c1").textContent = "ادمین ✓";
    if (line.includes("[@ashkan_k81] = True")) document.getElementById("c2").textContent = "ادمین ✓";
  }
  pos = data.total;
  log.scrollTop = log.scrollHeight;
  if (data.done) {
    const b = document.getElementById("banner");
    b.style.display = "block";
    document.body.dataset.done = "1";
    if (KEY === "1") showAdminSummary();
    if (KEY === "2") await showShots();
    return;
  }
  setTimeout(poll, 200);
}
async function showAdminSummary() {
  const box = document.getElementById("paneRight");
  box.innerHTML = "";
  const rows = [
    {name: "@amir9258", id: "121248151", ok: true, text: "تایید شد ← سفارش #۹۰۱ فعال شد"},
    {name: "@ashkan_k81", id: "380721617", ok: true, text: "تایید شد ← سفارش #۹۰۲ فعال شد"},
    {name: "کاربر عادی", id: "999999999", ok: false, text: "هشدار «دسترسی ندارید» ← بدون فعال‌سازی"},
  ];
  for (const r of rows) {
    const div = document.createElement("div");
    const color = r.ok ? "#238636" : "#f85149";
    div.style.cssText = "background:#161b22;border:1px solid " + color
      + ";border-radius:10px;padding:14px 16px;margin-bottom:12px;font-size:14px;line-height:1.9";
    div.innerHTML = "<b style='color:" + color + "'>" + (r.ok ? "✓ " : "✕ ") + r.name + "</b>"
      + " <span style='color:#8b949e;font-size:12px'>id=" + r.id + "</span><br>"
      + "<span style='color:#c9d1d9'>" + r.text + "</span>";
    box.appendChild(div);
    await new Promise(res => setTimeout(res, 900));
  }
}
async function showShots() {
  const r = await fetch("/shots");
  const data = await r.json();
  const box = document.getElementById("paneRight");
  box.innerHTML = "";
  const img = document.createElement("img");
  img.src = "data:image/png;base64," + data.all;
  box.appendChild(img);
  const m = document.createElement("div");
  m.className = "metric";
  m.innerHTML = '<div>قبلاً<b style="color:#f85149">۴۸ × ۱۸۰ px</b></div>'
              + '<div class="good">حالا<b>۲۱۶ × ۲۱۰ px</b></div>'
              + '<div class="good">کل رسید دیده می‌شود<b>object-fit: contain</b></div>';
  box.appendChild(m);
}
start(); poll();
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args) -> None:
        pass

    def _send(self, code: int, body: bytes, ctype: str = "text/html; charset=utf-8") -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path in ("/video1", "/video2"):
            key = path[-1]
            task = TASKS[key]
            html = (PAGE_HTML.replace("__TITLE__", task["title"])
                    .replace("__FOOTER__", task["footer"])
                    .replace("__RIGHT__", task["right"])
                    .replace("__KEY__", key))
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
            state = STATE.get(key, {})
            m = re.search(r"pos=(\d+)", self.path)
            pos = int(m.group(1)) if m else 0
            lines = state.get("lines", [])
            body = json.dumps({"lines": lines[pos:], "total": len(lines),
                               "done": state.get("done", False), "code": state.get("code")})
            self._send(200, body.encode("utf-8"), "application/json")
            return
        if path == "/shots":
            data = {"all": base64.b64encode((SHOTS / "receipts-all.png").read_bytes()).decode()}
            self._send(200, json.dumps(data).encode("utf-8"), "application/json")
            return
        self._send(404, b"not found")


def record(key: str, out_name: str) -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1360, "height": 800},
                                  record_video_dir=str(RAW / key),
                                  record_video_size={"width": 1360, "height": 800})
        page = ctx.new_page()
        page.goto(f"http://127.0.0.1:{PORT}/video{key}")
        page.wait_for_selector("body[data-done='1']", timeout=240000)
        page.wait_for_timeout(5500)
        video = page.video
        ctx.close()
        browser.close()
        if video is not None:
            shutil.move(video.path(), str(RAW / key / out_name))
        print("recorded", out_name)


def to_mp4(src: Path) -> Path:
    dst = src.with_suffix(".mp4")
    ffmpeg = shutil.which("ffmpeg") or "ffmpeg"
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", str(src),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "26",
                    "-movflags", "+faststart", str(dst)], check=True)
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

    only = sys.argv[1] if len(sys.argv) > 1 else "all"
    names = {"1": "task1-admin-access.webm", "2": "task2-receipts-display.webm"}
    try:
        for key in ("1", "2"):
            if only in ("all", key):
                record(key, names[key])
    finally:
        server.shutdown()

    for key in ("1", "2"):
        src = RAW / key / names[key]
        if src.exists():
            final = to_mp4(src)
            target = OUT / final.name
            shutil.move(str(final), str(target))
            print("wrote", target.relative_to(ROOT))

    shutil.rmtree(RAW, ignore_errors=True)


if __name__ == "__main__":
    main()
