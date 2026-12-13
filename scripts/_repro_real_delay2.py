#!/usr/bin/env python3
"""Repro v2: use LIVE reality keys for 443 + 2087, and diff them against the subscription output."""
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
BIN=/var/lib/marzban/xray-core/xray

python3 - <<'PY'
import json
live=json.load(open("/var/lib/marzban/xray_config.json"))
wu=json.load(open("/var/lib/marzban/xray_config.with_users.json"))
users=wu["inbounds"][0]["settings"]["clients"]
uid=[u for u in users][0]["id"]
print("USERS LIVE-SNAPSHOT:", len(users))
for ib in live["inbounds"]:
    rs=ib["streamSettings"]["realitySettings"]
    sid=rs["shortIds"]
    sid0 = sid[0] if isinstance(sid,list) else str(sid).split(",")[0]
    print(f"PORT {ib['port']} dest={rs['dest']} sni0={rs['serverNames'][0]} pbk={rs['publicKey'][:12]}... sid0={sid0} nSNI={len(rs['serverNames'])}")
    cfg={"log":{"loglevel":"info"},
      "inbounds":[{"tag":"s","listen":"127.0.0.1","port":10800+ib["port"]%100,"protocol":"socks","settings":{"udp":False}}],
      "outbounds":[{"tag":"proxy","protocol":"vless",
        "settings":{"vnext":[{"address":"127.0.0.1","port":ib["port"],"users":[{"id":uid,"encryption":"none","flow":""}]}]},
        "streamSettings":{"network":"tcp","security":"reality",
          "realitySettings":{"serverName":rs["serverNames"][0],"fingerprint":"chrome","publicKey":rs["publicKey"],"shortId":sid0,"spiderX":"/"}}}]}
    json.dump(cfg,open(f"/tmp/_c{ib['port']}.json","w"),indent=1)
PY

for P in 443 2087; do
  SP=$((10800+P%100))
  echo "================ PORT $P (socks $SP) ================"
  nohup $BIN run -c /tmp/_c$P.json > /tmp/_c$P.log 2>&1 &
  CPID=$!
  sleep 2
  printf "%-40s " "http://www.gstatic.com/generate_204"
  curl -s -o /dev/null -m 10 --socks5-hostname 127.0.0.1:$SP -w "code=%{http_code} total=%{time_total}\n" http://www.gstatic.com/generate_204
  printf "%-40s " "https://www.gstatic.com/generate_204"
  curl -s -o /dev/null -m 10 --socks5-hostname 127.0.0.1:$SP -w "code=%{http_code} total=%{time_total}\n" https://www.gstatic.com/generate_204
  printf "%-40s " "https://www.wikipedia.org/"
  curl -s -o /dev/null -m 10 --socks5-hostname 127.0.0.1:$SP -w "code=%{http_code} total=%{time_total}\n" https://www.wikipedia.org/
  echo "--- client log ---"
  grep -viE "started|Reading config|listening" /tmp/_c$P.log | tail -12
  kill $CPID 2>/dev/null; sleep 1; rm -f /tmp/_c$P.json
done
echo
echo "================ APPEARANCE OF THE ORIGINAL CONFIG TO A CLIENT ================"
echo "--- Marzban inbound record (used to build subscription links) ---"
python3 - <<'PY'
import json,sqlite3,os
p="/var/lib/marzban/db.sqlite3"
if os.path.exists(p):
    con=sqlite3.connect(p); cur=con.cursor()
    cur.execute("select name from sqlite_master where type='table'")
    print("tables:", [r[0] for r in cur.fetchall()])
    for t in ("inbounds","hosts","jwt"):
        try:
            cur.execute(f"select * from {t} limit 6")
            cols=[d[0] for d in cur.description]
            print(f"### {t}", cols)
            for r in cur.fetchall():
                print(str(r)[:600])
        except Exception as e:
            print(t,"->",e)
PY
'''

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(HOST, username="root", password=PASSWORD, timeout=30, look_for_keys=False, allow_agent=False)
stdin, stdout, stderr = c.exec_command("bash -s", timeout=240)
stdin.write(REMOTE)
stdin.channel.shutdown_write()
print(stdout.read().decode("utf-8", "replace"))
err = stderr.read().decode("utf-8", "replace")
if err.strip():
    print("--- STDERR ---")
    print(err[-3000:])
c.close()
