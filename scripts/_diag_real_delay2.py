#!/usr/bin/env python3
"""Focused diagnostics: what the 07:47 'upload speed' change did + live xray config."""
from __future__ import annotations

import sys
from pathlib import Path

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HOST = "185.202.113.159"
pw_file = Path(r"E:\ashkanmasoumian-backup\_tmp_falcon_pw_ok.txt")
PASSWORD = pw_file.read_text(encoding="utf-8").strip() if pw_file.exists() else "P0ia5pf1dySH^l~x"

REMOTE = r'''
echo "===== SYSCTL FILES CONTENT ====="
for f in /etc/sysctl.d/99-falcon-upload.conf /etc/sysctl.d/99-falcon-vpn-perf.conf /etc/sysctl.d/99-falcon-speed.conf; do echo "### $f"; cat "$f"; echo; done
echo "===== LIVE SYSCTL VALUES ====="
sysctl net.ipv4.tcp_wmem net.ipv4.tcp_rmem net.core.wmem_max net.core.rmem_max net.core.wmem_default net.core.rmem_default net.ipv4.tcp_sack net.ipv4.tcp_timestamps net.ipv4.tcp_window_scaling net.ipv4.tcp_notsent_lowat net.ipv4.tcp_slow_start_after_idle net.ipv4.tcp_no_metrics_save net.ipv4.tcp_adv_win_scale 2>/dev/null
echo
echo "===== XRAY PROCESS ====="
ps -eo pid,lstart,cmd | grep -iE "xray|sing-box|hysteria" | grep -v grep
echo
echo "===== XRAY CMDLINE ====="
tr '\0' ' ' < /proc/203823/cmdline; echo
echo "--- cwd / exe ---"
readlink -f /proc/203823/cwd; readlink -f /proc/203823/exe
echo "--- open config files ---"
ls -l /proc/203823/fd 2>/dev/null | grep -iE "json|yaml|conf" | head
echo
echo "===== HOW IT IS SUPERVISED ====="
systemctl list-units --all --no-pager 2>/dev/null | grep -iE "xray|v2ray|sing|proxy" | head
ls -l /etc/systemd/system/ | grep -iE "xray|v2ray|sing" 
crontab -l 2>/dev/null | head -20
echo
echo "===== XRAY CONFIG (values redacted, structure intact) ====="
CFG=/usr/local/etc/xray/config.json
[ -f "$CFG" ] || CFG=$(ls /usr/local/etc/xray/*.json /etc/xray/*.json 2>/dev/null | head -1)
echo "using: $CFG"
python3 - "$CFG" <<'PY'
import json,sys
p=sys.argv[1]; d=json.load(open(p))
SECRET={"privateKey","password","pass","id","uuid","publicKey","shortIds","seed","obfs","auth"}
def scrub(o):
    if isinstance(o,dict): return {k:("<<red>>" if k in SECRET else scrub(v)) for k,v in o.items()}
    if isinstance(o,list): return [scrub(i) for i in o]
    return o
for ib in d.get("inbounds",[]):
    cl=ib.get("settings",{}).get("clients")
    if cl: ib["settings"]["clients"]=[{"<n>":len(cl)}]
print(json.dumps(scrub(d),indent=1))
PY
echo
echo "===== XRAY LOG TAIL ====="
find /var/log -iname "*xray*" -o -iname "*v2ray*" 2>/dev/null | head
for L in /var/log/xray/error.log /var/log/xray/access.log; do [ -f "$L" ] && { echo "### $L"; tail -30 "$L"; }; done
echo
echo "===== IPTABLES INPUT/OUTPUT COUNTERS (443) ====="
iptables -L ufw-user-input -vn 2>/dev/null | head -30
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
