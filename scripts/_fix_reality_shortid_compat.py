#!/usr/bin/env python3
"""
Root cause #2: Reality shortId was rotated today 07:36 UTC
(d6dca68da11bd51e -> aabbccddeeff0011). Every config issued before that now fails
the Reality handshake -> falls back to apache -> v2rayNG 'real delay' = -1 ms.

Fix: keep the current shortId first (what new sub links get) and append the legacy
one, so already-distributed links work again. Additive, reversible.
"""
from __future__ import annotations

import sys
from pathlib import Path

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HOST = "185.202.113.159"
pw_file = Path(r"E:\ashkanmasoumian-backup\_tmp_falcon_pw_ok.txt")
PASSWORD = pw_file.read_text(encoding="utf-8").strip() if pw_file.exists() else "P0ia5pf1dySH^l~x"

APPLY = "--apply" in sys.argv

REMOTE_PREVIEW = r'''
python3 - <<'PY'
import json
d=json.load(open("/var/lib/marzban/xray_config.json"))
for ib in d["inbounds"]:
    rs=ib["streamSettings"].get("realitySettings")
    if rs: print(ib["port"], type(rs["shortIds"]).__name__, rs["shortIds"])
PY
'''

REMOTE_APPLY = r'''
set -euo pipefail
STAMP=$(date +%Y%m%d_%H%M%S)
cp /var/lib/marzban/xray_config.json /root/xray_config.json.bak-sidcompat-$STAMP
python3 - <<'PY'
import json,os
P="/var/lib/marzban/xray_config.json"
LEGACY="d6dca68da11bd51e"
d=json.load(open(P))
changed=False
for ib in d.get("inbounds",[]):
    rs=ib.get("streamSettings",{}).get("realitySettings")
    if not rs: continue
    sid=rs.get("shortIds")
    arr=[s for s in sid.split(",") if s] if isinstance(sid,str) else list(sid or [])
    if LEGACY not in arr:
        arr.append(LEGACY); changed=True
    rs["shortIds"]=arr
    print(f"inbound :{ib['port']} shortIds -> {arr}")
if changed:
    json.dump(d,open(P,"w"),indent=2,ensure_ascii=False)
    print("written")
else:
    print("already present, nothing written")
PY
echo "--- json valid? ---"
python3 -c "import json;json.load(open('/var/lib/marzban/xray_config.json'));print('OK')"

echo "--- restart xray via marzban API ---"
cd /root/falcon-bot
MU=$(grep -E "^MARZBAN_USERNAME=" .env | cut -d= -f2- | tr -d '"'"'"'')
MP=$(grep -E "^MARZBAN_PASSWORD=" .env | cut -d= -f2- | tr -d '"'"'"'')
TOK=$(curl -s -m 10 -X POST http://127.0.0.1:8000/api/admin/token -H "Content-Type: application/x-www-form-urlencoded" --data-urlencode "username=$MU" --data-urlencode "password=$MP" | python3 -c "import sys,json;print(json.load(sys.stdin)['access_token'])")
curl -s -m 20 -o /dev/null -w "core restart http=%{http_code}\n" -X POST http://127.0.0.1:8000/api/core/restart -H "Authorization: Bearer $TOK"
sleep 6
echo "--- live xray up? ---"
ps -eo pid,etime,cmd | grep "xray run" | grep -v grep
'''

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(HOST, username="root", password=PASSWORD, timeout=30, look_for_keys=False, allow_agent=False)
stdin, stdout, stderr = c.exec_command("bash -s", timeout=200)
stdin.write(REMOTE_APPLY if APPLY else REMOTE_PREVIEW)
stdin.channel.shutdown_write()
print(stdout.read().decode("utf-8", "replace"))
err = stderr.read().decode("utf-8", "replace")
if err.strip():
    print("--- STDERR ---")
    print(err[-2500:])
c.close()
