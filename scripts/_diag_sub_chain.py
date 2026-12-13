#!/usr/bin/env python3
"""Follow the public subscription chain end-to-end (bot link -> /s/<user> -> final config)."""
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
U=$(python3 -c "import sqlite3;print(sqlite3.connect('/var/lib/marzban/db.sqlite3').execute('select username from users order by id limit 1').fetchone()[0])")
echo "user=$U"
echo
echo "===== REDIRECT CHAIN /s/$U ====="
curl -sk -m 10 -o /dev/null -D - --resolve falconplus.ir:443:127.0.0.1 "https://falconplus.ir/s/$U" | grep -iE "^HTTP/|^location:"
echo
echo "===== FOLLOW ====="
curl -skL -m 15 --resolve falconplus.ir:443:127.0.0.1 -w "\nfinal_code=%{http_code} url=%{url_effective} bytes=%{size_download}\n" "https://falconplus.ir/s/$U" | tail -5
echo
echo "===== INJECTOR CODE (routes + upstream) ====="
grep -nE "8012|127.0.0.1:|def do_GET|/s/|/sub/|MARZBAN|UPSTREAM|token" /opt/falcon-sub-inject/app.py | head -30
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
