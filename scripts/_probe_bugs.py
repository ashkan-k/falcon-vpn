"""Probe production for the three reported bugs."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import paramiko

HOST = "76.13.146.52"
USER = "root"
PASSWORD = os.getenv("FALCON_VPS_PASSWORD", "")
if not PASSWORD:
    secret = Path(__file__).resolve().parent / ".vps_password"
    if secret.exists():
        PASSWORD = secret.read_text(encoding="utf-8").strip()
if not PASSWORD:
    raise SystemExit("missing password")


def main() -> None:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(
        HOST,
        username=USER,
        password=PASSWORD,
        timeout=25,
        look_for_keys=False,
        allow_agent=False,
    )

    cmds = [
        r"""python3 - <<'PY'
import sqlite3
db=sqlite3.connect('/root/falcon-bot/data/bot.db')
db.row_factory=sqlite3.Row
print('=== recent orders ===')
for r in db.execute('SELECT id,quantity,config_name,config_names,status,amount,plan_name,payment_method FROM orders ORDER BY id DESC LIMIT 12'):
    print(dict(r))
print('=== order 163/166 ===')
for r in db.execute('SELECT * FROM orders WHERE id IN (163,166)'):
    print({k:r[k] for k in r.keys()})
print('=== volume settings ===')
for r in db.execute("SELECT key,value FROM bot_settings WHERE key LIKE '%volume%' OR key LIKE '%pricing%'"):
    print(dict(r))
print('=== invoices ===')
try:
    adb=sqlite3.connect('/opt/falcon-admin/db.sqlite3')
except Exception:
    adb=None
# panel may share bot db — try both
for path in ['/opt/falcon-admin/db.sqlite3','/root/falcon-bot/data/bot.db','/opt/falcon-admin/data/bot.db']:
    try:
        c=sqlite3.connect(path)
        tables=[t[0] for t in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        if 'panel_invoice' in tables:
            print('invoices in', path)
            for r in c.execute('SELECT * FROM panel_invoice ORDER BY id DESC LIMIT 8'):
                print(r)
        c.close()
    except Exception as e:
        print('skip', path, e)
PY""",
        "grep -n 'invoice__\\|volume_price_per_gb\\|FV-' /opt/falcon-admin/panel/views.py | head -50",
        "grep -n 'volume_price_per_gb' /opt/falcon-admin/panel/plan_defaults.py /opt/falcon-admin/templates/panel/bot_settings.html 2>/dev/null",
        "sed -n '710,745p' /root/falcon-bot/handlers/shop.py",
        "tail -n 80 /opt/falcon-admin/logs/*.log 2>/dev/null; journalctl -u falcon-admin -n 40 --no-pager 2>/dev/null; ls /opt/falcon-admin/",
        "grep -RIn 'FieldError\\|invoice__model\\|Traceback' /var/log/nginx/ 2>/dev/null | tail -20; ls /var/log/gunicorn 2>/dev/null; ls /opt/falcon-admin/*.log 2>/dev/null",
    ]

    for cmd in cmds:
        print("\n===== CMD =====")
        _, stdout, stderr = client.exec_command(cmd, timeout=90)
        out = stdout.read().decode("utf-8", "replace")
        err = stderr.read().decode("utf-8", "replace")
        sys.stdout.write(out)
        if err.strip():
            sys.stdout.write("STDERR:\n" + err[:2000] + "\n")

    client.close()


if __name__ == "__main__":
    main()
