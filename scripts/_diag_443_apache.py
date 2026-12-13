#!/usr/bin/env python3
"""Diff today's 443 inbound changes + apache saturation + how users actually get their config."""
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
echo "===== 443 INBOUND ACROSS BACKUPS (dest / xver / sni) ====="
python3 - <<'PY'
import json,glob,os,re
files=sorted(glob.glob("/var/lib/marzban/xray_config.json.bak*"))+["/var/lib/marzban/xray_config.json"]
for f in files:
    try: d=json.load(open(f))
    except Exception as e: print(f,"ERR",e); continue
    for ib in d.get("inbounds",[]):
        if ib.get("port")==443:
            rs=ib["streamSettings"].get("realitySettings",{})
            print(f"{os.path.basename(f):45s} dest={rs.get('dest'):22s} xver={rs.get('xver')} sni={rs.get('serverNames')}")
PY
echo
echo "===== APACHE SATURATION ====="
echo "workers: $(pgrep -c apache2)"
ss -lnt 'sport = :4443' 2>/dev/null
ps -o pid,stat,etime,wchan:20,cmd -C apache2 | head -12
echo "--- states histogram ---"
ps -o stat= -C apache2 | sort | uniq -c
echo "--- apache MPM settings ---"
grep -rhnE "MaxRequestWorkers|ServerLimit|ThreadsPerChild|Timeout|KeepAliveTimeout|MaxConnectionsPerChild" /etc/apache2/apache2.conf /etc/apache2/conf-enabled/ /etc/apache2/mods-enabled/mpm_event.conf 2>/dev/null | head -20
echo
echo "===== HOW MANY CONNS TO 4443 AND WHO ====="
ss -tn state established '( sport = :4443 )' 2>/dev/null | head -8
echo "count: $(ss -tn state established '( sport = :4443 )' 2>/dev/null | tail -n +2 | wc -l)"
echo "recv-q on 443 listener:"; ss -lnt 'sport = :443'
echo
echo "===== USERS TABLE COLUMNS + SUB TOKEN ====="
python3 - <<'PY'
import sqlite3
c=sqlite3.connect("/var/lib/marzban/db.sqlite3"); c.row_factory=sqlite3.Row
cols=[r[1] for r in c.execute("PRAGMA table_info(users)")]
print("cols:", cols)
r=c.execute("select * from users order by id limit 1").fetchone()
for k in cols:
    v=str(r[k])
    print(f"  {k}: {v[:120]}")
PY
echo
echo "===== SUB ENDPOINT ====="
python3 - <<'PY'
import sqlite3,subprocess
c=sqlite3.connect("/var/lib/marzban/db.sqlite3")
u=c.execute("select username from users order by id limit 1").fetchone()[0]
print("user:",u)
for p in (f"/sub/{u}", f"/sub/{u}/", "/sub/"):
    out=subprocess.run(["curl","-s","-o","/dev/null","-w","%{http_code}","-m","6",f"http://127.0.0.1:8000{p}"],capture_output=True,text=True).stdout
    print(p, "->", out)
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
    print(err[-3000:])
c.close()
