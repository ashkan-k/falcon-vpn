#!/usr/bin/env python3
"""Confirm the real subscription_url handed to users still returns a config (200)."""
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
cd /root/falcon-bot 2>/dev/null || cd /opt/falcon-bot 2>/dev/null || true
MU=$(grep -E "^MARZBAN_USERNAME=" .env 2>/dev/null | cut -d= -f2- | tr -d '"'"'"'')
MP=$(grep -E "^MARZBAN_PASSWORD=" .env 2>/dev/null | cut -d= -f2- | tr -d '"'"'"'')
MB=$(grep -E "^MARZBAN_BASE_URL=" .env 2>/dev/null | cut -d= -f2- | tr -d '"'"'"'')
echo "marzban base: ${MB:-http://127.0.0.1:8000} user: ${MU:-<none>}"
BASE=${MB:-http://127.0.0.1:8000}
TOK=$(curl -s -m 10 -X POST "$BASE/api/admin/token" -H "Content-Type: application/x-www-form-urlencoded" --data-urlencode "username=$MU" --data-urlencode "password=$MP" | python3 -c "import sys,json;print(json.load(sys.stdin).get('access_token',''))" 2>/dev/null)
if [ -z "$TOK" ]; then echo "!! no admin token"; exit 0; fi
echo "token: ok"
U=$(python3 -c "import sqlite3;print(sqlite3.connect('/var/lib/marzban/db.sqlite3').execute('select username from users order by id limit 1').fetchone()[0])")
SUB=$(curl -s -m 10 "$BASE/api/user/$U" -H "Authorization: Bearer $TOK" | python3 -c "import sys,json;d=json.load(sys.stdin);print(d.get('subscription_url',''))")
echo "subscription_url(user): ${SUB%%/sub/*}/sub/<redacted>"
PATHONLY=$(echo "$SUB" | sed -E 's#^https?://[^/]+##')
echo "path: ${PATHONLY:0:12}...(masked)"
printf "%-22s " "sub direct 8000"
curl -s -m 8 -o /dev/null -w "code=%{http_code}\n" "http://127.0.0.1:8000$PATHONLY"
printf "%-22s " "sub via injector"
curl -s -m 8 -o /dev/null -w "code=%{http_code}\n" "http://127.0.0.1:8012$PATHONLY"
printf "%-22s " "sub via 443 public"
curl -sk -m 10 -o /dev/null --resolve falconplus.ir:443:127.0.0.1 -w "code=%{http_code}\n" "https://falconplus.ir$PATHONLY"
echo "--- first bytes of the config users receive ---"
curl -sk -m 10 --resolve falconplus.ir:443:127.0.0.1 "https://falconplus.ir$PATHONLY" | head -c 120 | sed -E 's#[A-Za-z0-9_-]{20,}#<x>#g'
echo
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
