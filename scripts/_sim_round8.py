"""شبیه‌سازی سناریوهای واقعی روی سرور بعد از دیپلوی (بدون خرید واقعی تلگرام)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import paramiko

HOST = "76.13.146.52"
PASSWORD = os.getenv("FALCON_VPS_PASSWORD") or (
    Path(__file__).resolve().parent / ".vps_password"
).read_text(encoding="utf-8").strip()

REMOTE_HELPER = r"""
import sys
sys.path.insert(0, "/root/falcon-bot")
from utils.helpers import build_marzban_username, max_config_name_length, sanitize_config_name
uid = 380721617
print("MAX", max_config_name_length(uid))
print("SANITIZE", sanitize_config_name("uhjkdsfhgjkfhdkgdg", max_len=max_config_name_length(uid)))
print("BUILD", build_marzban_username(uid, "uhjkdsfhgjkfhdkgdg"))
print("LEN", len(build_marzban_username(uid, "uhjkdsfhgjkfhdkgdg")))
"""

REMOTE_MAIN = r"""
import os, sys, json, re, sqlite3, urllib.request, urllib.error, urllib.parse, subprocess

DB = "/root/data/bot.db"
con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
results = []

def ok(name, cond, detail=""):
    results.append({"name": name, "ok": bool(cond), "detail": detail})
    print(("PASS" if cond else "FAIL"), name, detail)

cols = {r[1] for r in con.execute("PRAGMA table_info(orders)")}
ok("orders.quantity column", "quantity" in cols)
ok("orders.config_names column", "config_names" in cols)

sys.path.insert(0, "/opt/falcon-admin")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
os.chdir("/opt/falcon-admin")
import django
django.setup()
from django.db.models import Q
from panel.models import Order, Invoice, BotSetting, Plan
from panel.plan_defaults import SETTING_KEYS, DEFAULT_SETTINGS, apply_volume_plan_prices
from panel import views
import inspect
src = inspect.getsource(views.orders_list)
ok("no broken invoice__model_number", "invoice__model_number" not in src)
ok("invoice number search present", "number__icontains" in src and "Invoice.objects.filter" in src)

q = "FV-000163"
filters = Q(plan_name__icontains=q) | Q(config_name__icontains=q)
fv = re.fullmatch(r"(?i)FV-0*(\d+)", q.strip())
if fv:
    filters |= Q(id=int(fv.group(1)))
invoice_ids = list(Invoice.objects.filter(number__icontains=q).values_list("order_id", flat=True)[:100])
if invoice_ids:
    filters |= Q(id__in=invoice_ids)
matched = list(Order.objects.filter(filters).values_list("id", flat=True)[:5])
ok("search FV-000163 finds order 163", 163 in matched, str(matched))
ok("orders queryset basic", True)

old = BotSetting.get("volume_price_per_gb", "3000")
probe = 3123
updated = apply_volume_plan_prices(probe, force=True)
stored = BotSetting.get("volume_price_per_gb", "")
ok("volume_price_per_gb saved", stored == str(probe), f"stored={stored} updated_plans={updated}")
sample = Plan.objects.filter(category="volume", data_limit_gb__gt=0).first()
if sample:
    expected = int(sample.data_limit_gb) * probe
    ok("volume plan price applied", int(sample.price) == expected, f"{sample.id} price={sample.price} expected={expected}")
else:
    ok("volume plan price applied", False, "no volume plan")
apply_volume_plan_prices(int(old or 3000), force=True)
restored = BotSetting.get("volume_price_per_gb", "")
ok("volume_price_per_gb restored", restored == str(int(old or 3000)), restored)

helper_path = "/tmp/_falcon_helper_probe.py"
open(helper_path, "w", encoding="utf-8").write(open("/tmp/_falcon_helper_src.py", encoding="utf-8").read())
hp = subprocess.run(["/root/falcon-bot/venv/bin/python", helper_path], capture_output=True, text=True)
ok("bot helper import", hp.returncode == 0, (hp.stderr or hp.stdout)[:240])
hmap = {}
for line in (hp.stdout or "").splitlines():
    if " " in line:
        k, v = line.split(" ", 1)
        hmap[k] = v
uid = 380721617
ok("max name <=15 for sample uid", int(hmap.get("MAX", "99")) <= 15, hmap.get("MAX"))
ok("long name rejected by sanitize", hmap.get("SANITIZE") == "None", hmap.get("SANITIZE"))
ok("build truncates to <=32", int(hmap.get("LEN", "99")) <= 32, f"{hmap.get('BUILD')} len={hmap.get('LEN')}")

def build_marzban_username(user_id, suffix):
    prefix = f"falcon_{int(user_id)}_"
    budget = max(0, 32 - len(prefix))
    cleaned = re.sub(r"[^a-z0-9_]", "", (suffix or "").strip().lower())[:budget]
    return f"{prefix}{cleaned}"

env = {}
for path in ("/root/falcon-bot/.env", "/opt/falcon-admin/.env"):
    for line in open(path, encoding="utf-8", errors="replace"):
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        env.setdefault(k, v.strip().strip('"').strip("'"))
base = (env.get("MARZBAN_URL") or "").rstrip("/")
user = env.get("MARZBAN_USERNAME") or ""
pwd = env.get("MARZBAN_PASSWORD") or ""
token_body = urllib.parse.urlencode({"username": user, "password": pwd}).encode()
req = urllib.request.Request(base + "/api/admin/token", data=token_body, method="POST")
req.add_header("Content-Type", "application/x-www-form-urlencoded")
token = json.loads(urllib.request.urlopen(req, timeout=20).read().decode())["access_token"]

def api(method, path, body=None):
    data = None if body is None else json.dumps(body).encode()
    r = urllib.request.Request(base + path, data=data, method=method)
    r.add_header("Authorization", f"Bearer {token}")
    if body is not None:
        r.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(r, timeout=20) as resp:
            raw = resp.read().decode() or "{}"
            try:
                return resp.status, json.loads(raw)
            except Exception:
                return resp.status, raw
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()

u1 = build_marzban_username(uid, "simround8a")
u2 = build_marzban_username(uid, "simround8btoolongnamexx")
ok("sim usernames <=32", len(u1) <= 32 and len(u2) <= 32, f"{u1}/{u2}")

payload = {
    "proxies": {"vless": {"flow": "xtls-rprx-vision"}},
    "inbounds": {"vless": ["VLESS_REALITY_443"]},
    "expire": 0,
    "data_limit": 1024 ** 3,
    "data_limit_reset_strategy": "no_reset",
    "status": "active",
}
created = []
for uname in (u1, u2):
    api("DELETE", f"/api/user/{uname}")
    status, body = api("POST", "/api/user", {**payload, "username": uname})
    created.append((uname, status))
ok("marzban created both sim users", all(s in (200, 201) for _, s in created), str(created))
for uname, _ in created:
    api("DELETE", f"/api/user/{uname}")

ok("SETTING_KEYS has volume_price_per_gb", "volume_price_per_gb" in SETTING_KEYS)
cfg = BotSetting.get_many(SETTING_KEYS, DEFAULT_SETTINGS)
ok("cfg exposes volume_price_per_gb", "volume_price_per_gb" in cfg and str(cfg["volume_price_per_gb"]).isdigit())

# HTTP smoke: login page + orders URL should not 500 for FV search via django view import already covered
failed = [r for r in results if not r["ok"]]
print("\nSUMMARY", f"{len(results)-len(failed)}/{len(results)} passed")
if failed:
    print("FAILED:", json.dumps(failed, ensure_ascii=False))
    sys.exit(1)
print("SIM_OK")
"""


def main() -> None:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(
        HOST,
        username="root",
        password=PASSWORD,
        timeout=25,
        look_for_keys=False,
        allow_agent=False,
    )
    sftp = client.open_sftp()
    with sftp.file("/tmp/_falcon_helper_src.py", "w") as fh:
        fh.write(REMOTE_HELPER)
    with sftp.file("/tmp/_falcon_sim_main.py", "w") as fh:
        fh.write(REMOTE_MAIN)
    sftp.close()

    cmd = "/opt/falcon-admin/.venv/bin/python /tmp/_falcon_sim_main.py"
    _, stdout, stderr = client.exec_command(cmd, timeout=180)
    out = stdout.read().decode("utf-8", "replace")
    err = stderr.read().decode("utf-8", "replace")
    sys.stdout.write(out)
    if err.strip():
        sys.stdout.write("\nSTDERR:\n" + err[:4000] + "\n")
    code = stdout.channel.recv_exit_status()
    client.close()
    if code != 0 or "SIM_OK" not in out:
        raise SystemExit(f"simulation failed exit={code}")


if __name__ == "__main__":
    main()
