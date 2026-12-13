#!/usr/bin/env python3
"""Identify the 8012 sub service + check whether real subscription URLs resolve."""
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
echo "===== WHAT IS 8012 ====="
ss -lntp 'sport = :8012'
ps -o pid,etime,cmd -p 200608 2>/dev/null
ls -l /proc/200608/cwd 2>/dev/null
echo
echo "===== SUB URLS WITH A REAL USER ====="
U=$(python3 -c "import sqlite3;print(sqlite3.connect('/var/lib/marzban/db.sqlite3').execute('select username from users order by id limit 1').fetchone()[0])")
echo "user=$U"
for p in "/s/$U" "/sub/$U" "/s/$U/" ; do
  printf "%-28s " "$p"
  curl -sk -m 8 -o /dev/null --resolve falconplus.ir:443:127.0.0.1 -w "https=%{http_code}\n" "https://falconplus.ir$p"
done
echo "--- what the 8012 app says ---"
curl -s -m 5 "http://127.0.0.1:8012/s/$U" | head -c 300; echo
echo
echo "===== 8012 ACCESS LOG TAIL ====="
journalctl -u falcon-sub --no-pager -n 15 2>/dev/null || tail -15 /var/log/falcon-sub*.log 2>/dev/null || echo "(no unit/log found)"
echo
echo "===== USER ACTIVITY (last seen) ====="
python3 - <<'PY'
import sqlite3,datetime
c=sqlite3.connect("/var/lib/marzban/db.sqlite3")
rows=c.execute("select online_at from users where online_at is not null order by online_at desc limit 5").fetchall()
print("latest online_at:", [r[0] for r in rows])
now=datetime.datetime.utcnow()
for mins in (5,15,60):
    cut=(now-datetime.timedelta(minutes=mins)).strftime("%Y-%m-%d %H:%M:%S")
    n=c.execute("select count(*) from users where online_at > ?", (cut,)).fetchone()[0]
    print(f"active within {mins}m: {n}")
cols=[r[1] for r in c.execute("PRAGMA table_info(user_usage_logs)")]
print("usage log cols:", cols)
PY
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
