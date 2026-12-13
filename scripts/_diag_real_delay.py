#!/usr/bin/env python3
"""Read-only diagnostics for the 'v2rayNG real delay = -1 ms but connected' issue."""
from __future__ import annotations

import sys
from pathlib import Path

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HOST = "185.202.113.159"
pw_file = Path(r"E:\ashkanmasoumian-backup\_tmp_falcon_pw_ok.txt")
PASSWORD = pw_file.read_text(encoding="utf-8").strip() if pw_file.exists() else "P0ia5pf1dySH^l~x"

REMOTE = r'''
echo "===== DATE / UPTIME ====="
date -u; uptime
echo
echo "===== XRAY SERVICE ====="
systemctl is-active xray 2>/dev/null; systemctl is-active v2ray 2>/dev/null; systemctl is-active sing-box 2>/dev/null
for s in xray v2ray sing-box hysteria; do
  if systemctl list-unit-files 2>/dev/null | grep -q "^$s\.service"; then echo "--- $s ---"; systemctl status $s --no-pager -n 3 2>&1 | head -20; fi
done
echo
echo "===== XRAY BINARY / VERSION ====="
command -v xray; xray version 2>&1 | head -5
echo
echo "===== CONFIG PATH ====="
ls -l /usr/local/etc/xray/ 2>/dev/null; ls -l /etc/xray/ 2>/dev/null
echo
echo "===== CONFIG (redacted) ====="
for f in /usr/local/etc/xray/config.json /etc/xray/config.json; do
  if [ -f "$f" ]; then echo "### $f"; python3 - "$f" <<'PY'
import json,sys,re
p=sys.argv[1]
d=json.load(open(p))
def scrub(o):
    if isinstance(o,dict):
        return {k:("<<redacted>>" if k in ("privateKey","password","id","users","uuid","shortIds","publicKey","seed") else scrub(v)) for k,v in o.items()}
    if isinstance(o,list):
        return [scrub(i) for i in o]
    return o
d2=scrub(d)
# keep user count info but not values
if "inbounds" in d:
    for i,ib in enumerate(d["inbounds"]):
        us=ib.get("settings",{}).get("clients")
        if us: d2["inbounds"][i]["settings"]["clients"]=[{"id":"<count=%d>"%len(us)}]
print(json.dumps(d2,indent=1)[:12000])
PY
  fi
done
echo
echo "===== NET SYSCTL ====="
sysctl net.ipv4.tcp_congestion_control net.core.default_qdisc net.ipv4.tcp_fastopen net.ipv4.tcp_mtu_probing net.ipv4.ip_forward net.ipv6.conf.all.disable_ipv6 2>/dev/null
echo "--- recently changed sysctl files ---"
ls -lt --time-style=long-iso /etc/sysctl.d/ /etc/sysctl.conf 2>/dev/null | head -20
echo
echo "===== NETWORK IFACES / ROUTES ====="
ip -br a
ip route show table all | head -40
ip -6 route show | head -20
ip rule show
echo
echo "===== FIREWALL ====="
iptables -S 2>/dev/null | head -60
echo "--- nat ---"
iptables -t nat -S 2>/dev/null | head -60
echo "--- mangle ---"
iptables -t mangle -S 2>/dev/null | head -40
echo "--- nft ---"
nft list ruleset 2>/dev/null | head -40
echo
echo "===== DNS ====="
cat /etc/resolv.conf
echo "--- resolve test ---"
getent hosts www.gstatic.com; getent hosts cp.cloudflare.com; getent hosts www.google.com
echo
echo "===== OUTBOUND REACHABILITY FROM SERVER ====="
for u in http://www.gstatic.com/generate_204 http://cp.cloudflare.com/generate_204 https://www.gstatic.com/generate_204 https://cp.cloudflare.com/generate_204; do
  printf "%-45s " "$u"
  curl -s -o /dev/null -m 8 -w "code=%{http_code} dns=%{time_namelookup}s conn=%{time_connect}s tls=%{time_appconnect}s total=%{time_total}s\n" "$u" 2>&1 | tail -1
done
echo
echo "===== IPV6 OUT ====="
curl -6 -s -o /dev/null -m 6 -w "v6 code=%{http_code} total=%{time_total}\n" http://cp.cloudflare.com/generate_204 2>&1 | tail -1
echo
echo "===== LISTEN PORTS ====="
ss -lntup | head -40
echo
echo "===== RECENT NETWORK-RELATED CHANGES ====="
ls -lt --time-style=long-iso /etc/network/ /etc/netplan/ /etc/systemd/network/ 2>/dev/null | head -30
echo "--- journal: last 200 lines mentioning ip/route/iptables/sysctl ---"
journalctl --since "-3 days" --no-pager 2>/dev/null | grep -iE "iptables|nftables|sysctl|tcp_congestion|default_qdisc|mtu|route add|link (up|down)" | tail -40
echo
echo "===== XRAY GOVERSION / LOG FILE ====="
journalctl -u xray --since "-2 days" --no-pager 2>/dev/null | tail -40
ls -l /var/log/xray/ 2>/dev/null
tail -40 /var/log/xray/error.log 2>/dev/null
'''

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(HOST, username="root", password=PASSWORD, timeout=30, look_for_keys=False, allow_agent=False)
stdin, stdout, stderr = c.exec_command("bash -s", timeout=180)
stdin.write(REMOTE)
stdin.channel.shutdown_write()
out = stdout.read().decode("utf-8", "replace")
err = stderr.read().decode("utf-8", "replace")
print(out)
if err.strip():
    print("--- STDERR ---")
    print(err[-4000:])
c.close()
