#!/usr/bin/env python3
"""Fetch the live Marzban-generated xray config (secrets redacted) + docker state."""
from __future__ import annotations

import sys
from pathlib import Path

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HOST = "185.202.113.159"
pw_file = Path(r"E:\ashkanmasoumian-backup\_tmp_falcon_pw_ok.txt")
PASSWORD = pw_file.read_text(encoding="utf-8").strip() if pw_file.exists() else "P0ia5pf1dySH^l~x"

REMOTE = r'''
echo "===== DOCKER ====="
docker ps --format '{{.Names}}\t{{.Image}}\t{{.Status}}' 2>&1 | head -20
echo
echo "===== MARZBAN FILES ====="
ls -l /var/lib/marzban/ 2>/dev/null | head -30
ls -l /opt/marzban/ 2>/dev/null | head -20
echo
echo "===== CONFIG JSON ====="
for f in /var/lib/marzban/xray_config.json /opt/marzban/xray_config.json /var/lib/marzban/xray_config.1.json; do [ -f "$f" ] && echo "FOUND $f $(stat -c %y "$f")"; done
python3 - <<'PY'
import json,glob,os
cands = glob.glob("/var/lib/marzban/*.json") + glob.glob("/opt/marzban/*.json")
cands = [c for c in cands if "xray" in os.path.basename(c).lower()]
print("candidates:", cands)
for p in cands[:2]:
    try:
        d=json.load(open(p))
    except Exception as e:
        print(p, "ERR", e); continue
    print("### ", p)
    SECRET={"privateKey","password","pass","id","uuid","publicKey","shortIds","seed","obfs","auth","s","k"}
    def scrub(o):
        if isinstance(o,dict): return {k:("<<red>>" if k in SECRET else scrub(v)) for k,v in o.items()}
        if isinstance(o,list): return [scrub(i) for i in o]
        return o
    d2=json.loads(json.dumps(d))
    for ib in d2.get("inbounds",[]):
        cl=ib.get("settings",{}).get("clients")
        if cl: ib["settings"]["clients"]=[{"<n>":len(cl)}]
    print(json.dumps(scrub(d2),indent=1)[:9000])
PY
echo
echo "===== MARZBAN ENV (non-secret keys) ====="
grep -vE "PASSWORD|SECRET|TOKEN|KEY" /opt/marzban/.env 2>/dev/null | head -40
echo
echo "===== MARZBAN LOG (errors, last 2h) ====="
docker logs --since 3h marzban 2>&1 | grep -iE "error|exception|fail|blocked|timeout" | tail -25
echo "--- tail ---"
docker logs --tail 25 marzban 2>&1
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
