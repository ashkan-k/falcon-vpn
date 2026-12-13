#!/usr/bin/env python3
"""
Reproduce v2rayNG 'real delay' server-side.

Runs a throwaway xray client on the VPS: socks 127.0.0.1:10808 -> VLESS/REALITY to
127.0.0.1:443, using a real user from the live config, then curls the same test URLs
v2rayNG uses. Read-only apart from a temp config file + a short-lived process.
"""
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
$BIN version | head -2
echo

python3 - <<'PY'
import json
d=json.load(open("/var/lib/marzban/xray_config.with_users.json"))
ib=[i for i in d["inbounds"] if i["port"]==443][0]
rs=ib["streamSettings"]["realitySettings"]
cl=ib["settings"]["clients"]
print("CLIENTS", len(cl))
c=cl[0]
print("PICK flow=", c.get("flow"), " email=", c.get("email"))
cfg={
 "log":{"loglevel":"info"},
 "inbounds":[{"tag":"socks-in","listen":"127.0.0.1","port":10808,"protocol":"socks","settings":{"udp":False}}],
 "outbounds":[{
   "tag":"proxy","protocol":"vless",
   "settings":{"vnext":[{"address":"127.0.0.1","port":443,"users":[{"id":c["id"],"encryption":"none","flow":c.get("flow") or ""}]}]},
   "streamSettings":{"network":"tcp","security":"reality",
     "realitySettings":{"serverName":rs["serverNames"][0],"fingerprint":"chrome","publicKey":rs["publicKey"],"shortId":rs["shortIds"][0] if isinstance(rs["shortIds"],list) else rs["shortIds"].split(",")[0],"spiderX":"/"}}
 }]
}
json.dump(cfg,open("/tmp/_pingtest_client.json","w"),indent=1)
print("SNI", rs["serverNames"][0])
PY

echo "--- start test client ---"
nohup $BIN run -c /tmp/_pingtest_client.json > /tmp/_pingtest_client.log 2>&1 &
CPID=$!
sleep 2
echo "client pid $CPID alive=$(kill -0 $CPID 2>/dev/null && echo yes || echo no)"
head -20 /tmp/_pingtest_client.log

echo
echo "===== THROUGH PROXY (what v2rayNG real-delay does) ====="
for u in http://www.gstatic.com/generate_204 http://cp.cloudflare.com/generate_204 https://www.gstatic.com/generate_204 https://www.google.com/generate_204 http://www.google.com/generate_204; do
  printf "%-45s " "$u"
  curl -s -o /dev/null -m 8 --socks5-hostname 127.0.0.1:10808 -w "code=%{http_code} dns=%{time_namelookup} conn=%{time_connect} tls=%{time_appconnect} total=%{time_total}\n" "$u" 2>&1 | tail -1
done
echo
echo "--- plain HTTP (non-TLS) through proxy ---"
printf "%-45s " "http://neverssl.com/"
curl -s -o /dev/null -m 8 --socks5-hostname 127.0.0.1:10808 -w "code=%{http_code} total=%{time_total}\n" http://neverssl.com/ 2>&1 | tail -1

echo
echo "===== CONTROL: same URLs direct from server ====="
for u in http://www.gstatic.com/generate_204 https://www.gstatic.com/generate_204; do
  printf "%-45s " "$u"
  curl -s -o /dev/null -m 8 -w "code=%{http_code} total=%{time_total}\n" "$u" 2>&1 | tail -1
done

echo
echo "===== CLIENT LOG AFTER TESTS ====="
tail -40 /tmp/_pingtest_client.log
kill $CPID 2>/dev/null
sleep 1
rm -f /tmp/_pingtest_client.json
echo "cleaned"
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
