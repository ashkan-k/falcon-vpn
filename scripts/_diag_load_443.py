#!/usr/bin/env python3
"""Measure 443/4443 load, then (optionally) relieve apache and re-test the Reality handshake."""
from __future__ import annotations

import sys
from pathlib import Path

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HOST = "185.202.113.159"
pw_file = Path(r"E:\ashkanmasoumian-backup\_tmp_falcon_pw_ok.txt")
PASSWORD = pw_file.read_text(encoding="utf-8").strip() if pw_file.exists() else "P0ia5pf1dySH^l~x"

APPLY = "--apply" in sys.argv

REMOTE = r'''
set -u
echo "===== ESTABLISHED ON 443 (clients) ====="
ss -tn state established '( sport = :443 )' 2>/dev/null | tail -n +2 | wc -l
echo "--- top source IPs ---"
ss -tn state established '( sport = :443 )' 2>/dev/null | tail -n +2 | awk '{print $4}' | cut -d: -f1 | sort | uniq -c | sort -rn | head -10
echo
echo "===== CONNECTION RATE (new conns to 443 over 10s) ====="
python3 - <<'PY'
import time,subprocess
def count():
    out=subprocess.run(["ss","-Htn","( sport = :443 or sport = :4443 )"],capture_output=True,text=True).stdout
    return len([l for l in out.splitlines() if l.strip()])
a=count(); time.sleep(10); b=count()
print(f"open sockets 443/4443: {a} -> {b} (delta {b-a})")
PY
echo
echo "===== CONNTRACK / KERNEL PRESSURE ====="
conntrack -C 2>/dev/null || echo "conntrack tool absent"
dmesg 2>/dev/null | tail -8
echo "somaxconn=$(sysctl -n net.core.somaxconn) syn_backlog=$(sysctl -n net.ipv4.tcp_max_syn_backlog)"
echo
echo "===== APACHE 4443 VHOST CONFIG ====="
sed -n '1,60p' /etc/apache2/sites-available/falconplus-ssl.conf
echo
echo "===== XRAY ROUTING / POLICY (current) ====="
python3 -c "
import json;d=json.load(open('/var/lib/marzban/xray_config.json'))
print('routing:',json.dumps(d.get('routing'),indent=1))
print('policy:',json.dumps(d.get('policy'),indent=1))
print('dns:',json.dumps(d.get('dns'),indent=1))
"
echo
echo "===== QUICK 443 REALITY PROBE (loopback, 6s) ====="
curl -sk -m 6 -o /dev/null --resolve falconplus.ir:443:127.0.0.1 -w "site-via-443 code=%{http_code} tls=%{time_appconnect} total=%{time_total}\n" https://falconplus.ir/ || echo "site-via-443 FAIL"
'''

if APPLY:
    REMOTE += r'''
echo
echo "############ APPLYING FIX ############"
set -e
STAMP=$(date +%Y%m%d_%H%M%S)
cp /etc/apache2/sites-available/falconplus-ssl.conf /root/falconplus-ssl.conf.bak-$STAMP
cp /etc/apache2/mods-available/mpm_event.conf /root/mpm_event.conf.bak-$STAMP 2>/dev/null || true
echo "backup: $STAMP"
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
