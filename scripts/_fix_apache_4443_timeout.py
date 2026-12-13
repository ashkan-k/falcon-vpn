#!/usr/bin/env python3
"""
Fix: apache:4443 (Reality fallback on 443) wedges because every stuck handshake
holds a worker thread for Timeout=300s. 150 workers -> after ~12 min of load the
listener stops accepting and every NEW Reality handshake on 443 dies
(v2rayNG 'real delay' = -1 ms, while already-open tunnels keep working).

Changes (reversible, backed up):
  * 4443 vhost: Timeout 20, KeepAlive Off, RequestReadTimeout header=10
  * mpm_event: MaxRequestWorkers 150->300, ServerLimit 12, MaxConnectionsPerChild 1000
  * restart apache, verify 443 site + Reality handshake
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
STAMP=$(date +%Y%m%d_%H%M%S)
VH=/etc/apache2/sites-available/falconplus-ssl.conf
MPM=/etc/apache2/mods-available/mpm_event.conf
cp "$VH" /root/falconplus-ssl.conf.bak-$STAMP
cp "$MPM" /root/mpm_event.conf.bak-$STAMP
echo "backups: /root/*.bak-$STAMP"

python3 - "$VH" "$MPM" <<'PY'
import sys,re
vh,mpm=sys.argv[1],sys.argv[2]

s=open(vh).read()
if "Reality fallback: keep handshakes short" not in s:
    extra = (
        "    RemoteIPProxyProtocol On\n"
        "    # Reality fallback: keep handshakes short\n"
        "    # Every TLS attempt on :443 opens one connection here; a stuck one must\n"
        "    # not hold a worker for 300s (that wedged the whole 443 inbound).\n"
        "    Timeout 20\n"
        "    KeepAlive Off\n"
        "    RequestReadTimeout header=10 body=20\n"
    )
    s=s.replace("    RemoteIPProxyProtocol On\n", extra, 1)
    open(vh,"w").write(s)
    print("vhost patched")
else:
    print("vhost already patched")

m=open(mpm).read()
def setd(txt,key,val):
    if re.search(rf"^\s*{key}\s+.*$", txt, re.M):
        return re.sub(rf"^\s*{key}\s+.*$", f"{key:<24} {val}", txt, flags=re.M)
    return txt.rstrip()+f"\n{key:<24} {val}\n"
m=setd(m,"ServerLimit","12")
m=setd(m,"MaxRequestWorkers","300")
m=setd(m,"MaxConnectionsPerChild","1000")
open(mpm,"w").write(m)
print("mpm patched")
PY

echo "--- configtest ---"
apache2ctl configtest
echo "--- effective mpm ---"
grep -vE "^#|^$" /etc/apache2/mods-enabled/mpm_event.conf
echo "--- vhost head ---"
sed -n '1,12p' "$VH"
echo
echo "--- restart ---"
systemctl restart apache2
sleep 3
systemctl is-active apache2
echo
echo "===== AFTER RESTART ====="
echo "4443 listener:"; ss -lnt 'sport = :4443'
echo "established to 4443: $(ss -Htn state established '( sport = :4443 )' | wc -l)"
echo
printf "%-42s " "site via 443 (through xray reality)"
curl -sk -m 10 -o /dev/null --resolve falconplus.ir:443:127.0.0.1 -w "code=%{http_code} tls=%{time_appconnect} total=%{time_total}\n" https://falconplus.ir/ || echo FAIL
printf "%-42s " "site via 443 www"
curl -sk -m 10 -o /dev/null --resolve www.falconplus.ir:443:127.0.0.1 -w "code=%{http_code} tls=%{time_appconnect} total=%{time_total}\n" https://www.falconplus.ir/ || echo FAIL
printf "%-42s " "sub page via 443"
curl -sk -m 10 -o /dev/null --resolve falconplus.ir:443:127.0.0.1 -w "code=%{http_code} total=%{time_total}\n" https://falconplus.ir/s/ || echo FAIL
printf "%-42s " "http port 80"
curl -s -m 10 -o /dev/null -H 'Host: falconplus.ir' -w "code=%{http_code} total=%{time_total}\n" http://127.0.0.1/ || echo FAIL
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
