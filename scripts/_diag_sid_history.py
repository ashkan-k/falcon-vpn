#!/usr/bin/env python3
"""Did the Reality keys (pbk/sid) change today? If yes, old client links are dead even now."""
from __future__ import annotations

import sys
from pathlib import Path

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HOST = "185.202.113.159"
pw_file = Path(r"E:\ashkanmasoumian-backup\_tmp_falcon_pw_ok.txt")
PASSWORD = pw_file.read_text(encoding="utf-8").strip() if pw_file.exists() else "P0ia5pf1dySH^l~x"

REMOTE = r'''
python3 - <<'PY'
import json,glob,os
files=sorted(glob.glob("/var/lib/marzban/xray_config.json.bak*"))+["/var/lib/marzban/xray_config.json"]
for f in files:
    try: d=json.load(open(f))
    except Exception: continue
    out=[]
    for ib in d.get("inbounds",[]):
        rs=ib.get("streamSettings",{}).get("realitySettings")
        if not rs: continue
        sid=rs.get("shortIds"); sid0=sid[0] if isinstance(sid,list) else str(sid).split(",")[0]
        pbk=str(rs.get("publicKey",""))[-6:]
        out.append(f":{ib['port']} sid={sid0} pbk..{pbk}")
    print(f"{os.path.basename(f)[:42]:44s} {' | '.join(out)}")
PY
'''

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(HOST, username="root", password=PASSWORD, timeout=30, look_for_keys=False, allow_agent=False)
stdin, stdout, stderr = c.exec_command("bash -s", timeout=120)
stdin.write(REMOTE)
stdin.channel.shutdown_write()
print(stdout.read().decode("utf-8", "replace"))
err = stderr.read().decode("utf-8", "replace")
if err.strip():
    print("--- STDERR ---")
    print(err[-800:])
c.close()
