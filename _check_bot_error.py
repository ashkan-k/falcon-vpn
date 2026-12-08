#!/usr/bin/env python3
import paramiko
from pathlib import Path

HOST = "185.202.113.159"
pw_file = Path(r"E:\ashkanmasoumian-backup\_tmp_falcon_pw_ok.txt")
PASSWORD = pw_file.read_text(encoding="utf-8").strip() if pw_file.exists() else "P0ia5pf1dySH^l~x"

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(HOST, username="root", password=PASSWORD, timeout=25, allow_agent=False, look_for_keys=False)

cmds = [
    "systemctl is-active falcon-bot; systemctl is-active falcon-admin; docker ps --format '{{.Names}} {{.Status}}' | head -5",
    "journalctl -u falcon-bot --no-pager -n 150",
    "echo '---ENV BOT---'; grep -E 'MARZBAN|DB_PATH|RECEIPTS|PUBLIC|NOTIFY' /root/falcon-bot/.env || true",
    "python3 - <<'PY'\nimport sqlite3\ncon=sqlite3.connect('/root/data/bot.db')\ncon.row_factory=sqlite3.Row\ncur=con.cursor()\nprint('servers:')\nfor r in cur.execute('SELECT id,name,location,api_url,username,inbound_tag,is_default,is_active FROM panel_vpnserver'):\n print(dict(r))\nprint('order151:')\nrow=cur.execute('SELECT id,status,plan_name,server_id,payment_method,receipt_file FROM orders WHERE id=151').fetchone()\nprint(dict(row) if row else None)\ncon.close()\nPY",
    "curl -sS -o /dev/null -w 'marzban_local:%{http_code}\\n' --max-time 8 http://127.0.0.1:8000/dashboard/ || true",
    "curl -skS -o /dev/null -w 'falconplus_https:%{http_code}\\n' --max-time 8 https://falconplus.ir/dashboard/ || true",
]

for cmd in cmds:
    print(f"\n===== {cmd[:110]} =====")
    stdin, stdout, stderr = c.exec_command(cmd, timeout=90)
    print(stdout.read().decode("utf-8", "replace"))
    err = stderr.read().decode("utf-8", "replace")
    if err.strip():
        print("STDERR:", err[:2500])
c.close()
