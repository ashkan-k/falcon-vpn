#!/usr/bin/env python3
"""
Refinement: KeepAlive Off forces a fresh Reality handshake per asset on the public
site, which adds load to the very queue we just fixed. Keep keep-alive but cap it
tightly so idle workers are released fast.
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
set -euo pipefail
VH=/etc/apache2/sites-available/falconplus-ssl.conf
STAMP=$(date +%Y%m%d_%H%M%S)
cp "$VH" /root/falconplus-ssl.conf.bak2-$STAMP
python3 - "$VH" <<'PY'
import sys
p=sys.argv[1]; s=open(p).read()
s=s.replace("    KeepAlive Off\n",
  "    KeepAlive On\n    KeepAliveTimeout 2\n    MaxKeepAliveRequests 50\n",1)
open(p,"w").write(s)
PY
sed -n '1,14p' "$VH"
apache2ctl configtest
systemctl reload apache2
sleep 2
echo "--- after reload ---"
systemctl is-active apache2
ss -lntH 'sport = :4443' | awk '{print "acceptq="$2}'
for i in 1 2 3; do
  printf "site443 try%d " $i
  curl -sk -m 8 -o /dev/null --resolve falconplus.ir:443:127.0.0.1 -w "code=%{http_code} tls=%{time_appconnect} total=%{time_total}\n" https://falconplus.ir/
done
printf "%-12s " "assets"
curl -sk -m 8 -o /dev/null --resolve falconplus.ir:443:127.0.0.1 -w "code=%{http_code}\n" https://falconplus.ir/statics/ 2>/dev/null || true
echo
echo "--- guard log ---"
cat /var/log/falcon-443-guard.log 2>/dev/null | tail -5 || echo "(empty - no wedge events)"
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
