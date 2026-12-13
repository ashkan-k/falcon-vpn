#!/usr/bin/env python3
"""
Install a tiny watchdog for the Reality fallback accept-queue and verify the fix
over the public IP (real network path, not loopback) + observe the queue for 90s.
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
echo "===== INSTALL 443 GUARD ====="
cat > /usr/local/bin/falcon-443-guard.sh <<'EOS'
#!/bin/bash
# Falcon: apache:4443 is the Reality fallback for the :443 inbound. If its accept
# queue backs up, new Reality handshakes stall (clients connect but every new
# connection dies -> v2rayNG real-delay = -1 ms). Reload gracefully before that.
LOG=/var/log/falcon-443-guard.log
THRESH=40
q=$(ss -lntH 'sport = :4443' 2>/dev/null | awk 'NR==1{print $2}')
[ -z "$q" ] && exit 0
if ! systemctl is-active --quiet apache2; then
  echo "$(date -u +%FT%TZ) apache2 down -> start" >> "$LOG"
  systemctl start apache2; exit 0
fi
if [ "$q" -ge "$THRESH" ]; then
  echo "$(date -u +%FT%TZ) accept-queue=$q -> graceful reload" >> "$LOG"
  systemctl reload apache2
fi
EOS
chmod +x /usr/local/bin/falcon-443-guard.sh
cat > /etc/cron.d/falcon-443-guard <<'EOS'
*/2 * * * * root /usr/local/bin/falcon-443-guard.sh
EOS
chmod 644 /etc/cron.d/falcon-443-guard
/usr/local/bin/falcon-443-guard.sh && echo "guard installed + first run ok"

echo
echo "===== PUBLIC-IP REALITY PROBE (185.202.113.159:443, not loopback) ====="
python3 - <<'PY'
import json
live=json.load(open("/var/lib/marzban/xray_config.json"))
wu=json.load(open("/var/lib/marzban/xray_config.with_users.json"))
uid=wu["inbounds"][0]["settings"]["clients"][0]["id"]
ib=[i for i in live["inbounds"] if i["port"]==443][0]
rs=ib["streamSettings"]["realitySettings"]
sid=rs["shortIds"]; sid0=sid[0] if isinstance(sid,list) else str(sid).split(",")[0]
cfg={"log":{"loglevel":"warning"},
 "inbounds":[{"tag":"s","listen":"127.0.0.1","port":10899,"protocol":"socks","settings":{"udp":False}}],
 "outbounds":[{"tag":"proxy","protocol":"vless",
  "settings":{"vnext":[{"address":"185.202.113.159","port":443,"users":[{"id":uid,"encryption":"none","flow":""}]}]},
  "streamSettings":{"network":"tcp","security":"reality",
   "realitySettings":{"serverName":rs["serverNames"][0],"fingerprint":"chrome","publicKey":rs["publicKey"],"shortId":sid0,"spiderX":"/"}}}]}
json.dump(cfg,open("/tmp/_pub.json","w"))
PY
/var/lib/marzban/xray-core/xray run -c /tmp/_pub.json > /tmp/_pub.log 2>&1 &
PP=$!
sleep 2
for i in 1 2 3; do
  printf "public-443 try%d  " $i
  curl -s -o /dev/null -m 8 --socks5-hostname 127.0.0.1:10899 -w "code=%{http_code} total=%{time_total}\n" http://www.gstatic.com/generate_204
done
printf "public-443 https   "
curl -s -o /dev/null -m 8 --socks5-hostname 127.0.0.1:10899 -w "code=%{http_code} total=%{time_total}\n" https://www.gstatic.com/generate_204
kill $PP 2>/dev/null; rm -f /tmp/_pub.json

echo
echo "===== 90s QUEUE OBSERVATION ====="
for i in $(seq 1 9); do
  q=$(ss -lntH 'sport = :4443' | awk 'NR==1{print $2}')
  e=$(ss -Htn state established '( sport = :4443 )' | wc -l)
  c443=$(ss -Htn state established '( sport = :443 )' | wc -l)
  echo "$(date -u +%H:%M:%S) acceptq4443=$q  est4443=$e  clients443=$c443  apache_procs=$(pgrep -c apache2)"
  sleep 10
done

echo
echo "===== GUARD LOG / CRON ====="
ls -l /etc/cron.d/falcon-443-guard /usr/local/bin/falcon-443-guard.sh
cat /var/log/falcon-443-guard.log 2>/dev/null | tail -5 || echo "(no events yet - good)"
echo
echo "===== APACHE ERRORS SINCE RESTART ====="
tail -5 /var/log/apache2/error.log
'''

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(HOST, username="root", password=PASSWORD, timeout=30, look_for_keys=False, allow_agent=False)
stdin, stdout, stderr = c.exec_command("bash -s", timeout=300)
stdin.write(REMOTE)
stdin.channel.shutdown_write()
print(stdout.read().decode("utf-8", "replace"))
err = stderr.read().decode("utf-8", "replace")
if err.strip():
    print("--- STDERR ---")
    print(err[-2000:])
c.close()
