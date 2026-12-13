#!/usr/bin/env python3
"""Post-fix regression check on the 443 vhost (site, panel, sub) + usage evidence."""
from __future__ import annotations

import sys
from pathlib import Path

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HOST = "185.202.113.159"
pw_file = Path(r"E:\ashkanmasoumian-backup\_tmp_falcon_pw_ok.txt")
PASSWORD = pw_file.read_text(encoding="utf-8").strip() if pw_file.exists() else "P0ia5pf1dySH^l~x"

REMOTE = r'''
set -u
echo "===== 443 VHOST REGRESSION (through xray -> apache) ====="
for p in / /dashboard/ /api/ /sub/ /falcon/ /s/; do
  printf "%-14s " "$p"
  curl -sk -m 10 -o /dev/null --resolve falconplus.ir:443:127.0.0.1 -w "code=%{http_code} total=%{time_total}\n" "https://falconplus.ir$p"
done
echo
echo "===== DIRECT BACKENDS ====="
for p in "8011/falcon/" "8000/dashboard/" "8012/sub/" "8000/"; do
  printf "%-20s " "$p"
  curl -s -m 6 -o /dev/null -w "code=%{http_code}\n" "http://127.0.0.1:$p"
done
echo
echo "===== TRAFFIC EVIDENCE (marzban usage last 6h, per hour) ====="
python3 - <<'PY'
import sqlite3
c=sqlite3.connect("/var/lib/marzban/db.sqlite3")
try:
    rows=c.execute("""select strftime('%Y-%m-%d %H', created_at) h, sum(used_traffic) bytes
                      from user_usage_logs group by h order by h desc limit 12""").fetchall()
    for h,b in rows:
        print(f"{h}  {b/1e6:10.1f} MB")
except Exception as e:
    print("usage log query failed:", e)
print()
print("online users now:", c.execute("select count(*) from users where online_at is not null").fetchone()[0])
print("users seen in last 10 min:", c.execute("select count(*) from users where online_at > datetime('now','-10 minutes')").fetchone()[0])
print("users seen 11:00-14:30 UTC:", c.execute("select count(*) from users where online_at between datetime('now','-3 hours') and datetime('now','-20 minutes')").fetchone()[0])
PY
echo
echo "===== APACHE / XRAY HEALTH ====="
systemctl is-active apache2; systemctl is-active cron
ps -o pid,etime,cmd -C apache2 | head -8
ss -lntH 'sport = :4443' | awk '{print "4443 acceptq="$2}'
free -m | sed -n 2p
echo
echo "===== GUARD FILE ====="
cat /etc/cron.d/falcon-443-guard
'''

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(HOST, username="root", password=PASSWORD, timeout=30, look_for_keys=False, allow_agent=False)
stdin, stdout, stderr = c.exec_command("bash -s", timeout=180)
stdin.write(REMOTE)
stdin.channel.shutdown_write()
print(stdout.read().decode("utf-8", "replace"))
err = stderr.read().decode("utf-8", "replace")
if err.strip():
    print("--- STDERR ---")
    print(err[-1500:])
c.close()
