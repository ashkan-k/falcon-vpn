#!/usr/bin/env python3
"""Diagnose why Marzban has 0 runtime clients."""
from __future__ import annotations

import sys

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REMOTE = r'''
import json, sqlite3, subprocess, urllib.request, traceback
from pathlib import Path
from collections import defaultdict

DB = "/var/lib/marzban/db.sqlite3"
conn = sqlite3.connect(DB)
conn.row_factory = sqlite3.Row

print("=== TABLES ===")
print([r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")])

print("=== INBOUNDS ===")
for r in conn.execute("SELECT * FROM inbounds"):
    print(dict(r))

print("=== PROXY TYPES ===")
print(list(conn.execute("SELECT type, COUNT(*) c FROM proxies GROUP BY type")))

print("=== ACTIVE USERS ===")
print(conn.execute("SELECT COUNT(*) c FROM users WHERE status='active'").fetchone()["c"])

print("=== EXCLUDE ASSOC ===")
try:
    print("count", conn.execute("SELECT COUNT(*) c FROM exclude_inbounds_association").fetchone()["c"])
    print("sample", [dict(r) for r in conn.execute("SELECT * FROM exclude_inbounds_association LIMIT 5")])
except Exception as e:
    print("err", e)

u = conn.execute(
    "SELECT id,username,status FROM users WHERE username LIKE '%cloudtigerl%' OR username LIKE '%380721617%'"
).fetchall()
print("=== USER cloudtigerl ===", [dict(x) for x in u])

if u:
    uid = u[0]["id"]
    for p in conn.execute("SELECT * FROM proxies WHERE user_id=?", (uid,)):
        d = dict(p)
        print("PROXY", d)
    try:
        for r in conn.execute(
            "SELECT e.user_id, i.tag FROM exclude_inbounds_association e JOIN inbounds i ON i.id=e.inbound_id WHERE e.user_id=?",
            (uid,),
        ):
            print("EXCLUDE", dict(r))
    except Exception as e:
        print("exclude err", e)

# Simulate include_db_users query from Marzban source
print("=== SIMULATE include_db_users ===")
try:
    # Find exact query used
    src = subprocess.check_output(
        "docker exec marzban-marzban-1 sed -n '300,400p' /code/app/xray/config.py",
        shell=True,
    ).decode()
    print(src)
except Exception as e:
    print(e)

# Check hosts table / proxy inbound mapping
print("=== hosts ===")
try:
    for r in conn.execute("SELECT * FROM hosts LIMIT 20"):
        print(dict(r))
except Exception as e:
    print(e)

# Check how inbounds_by_protocol is built - look at config.py init
print("=== XRayConfig init excerpt ===")
print(subprocess.check_output(
    "docker exec marzban-marzban-1 sed -n '1,120p' /code/app/xray/config.py",
    shell=True,
).decode())

print("=== include_db_users full ===")
print(subprocess.check_output(
    "docker exec marzban-marzban-1 sed -n '300,480p' /code/app/xray/config.py",
    shell=True,
).decode())

# Check runtime via API
data = b"username=ashkanamir&password=F%40lC0n%23Adm1n%212026"
req = urllib.request.Request(
    "http://127.0.0.1:8000/api/admin/token",
    data=data,
    headers={"Content-Type": "application/x-www-form-urlencoded"},
    method="POST",
)
tok = json.load(urllib.request.urlopen(req, timeout=20))["access_token"]
raw = urllib.request.urlopen(
    urllib.request.Request(
        "http://127.0.0.1:8000/api/core/config",
        headers={"Authorization": "Bearer " + tok},
    ),
    timeout=30,
).read().decode()
core = json.loads(raw)
if isinstance(core, str):
    core = json.loads(core)
print("=== RUNTIME ===")
for ib in core.get("inbounds", []):
    clients = ((ib.get("settings") or {}).get("clients") or [])
    print(ib.get("tag"), ib.get("protocol"), "port", ib.get("port"), "clients", len(clients))
print("uuid in runtime", "777ced7d-1e17-4aea-930f-5c6312f229c6" in raw)
print("runtime bytes", len(raw))

# Check xray process and API inbound
print("=== docker logs tail ===")
print(subprocess.check_output("docker logs marzban-marzban-1 --tail 40 2>&1", shell=True).decode()[-3000:])

# Try calling include_db_users inside container
print("=== try inject inside container ===")
inject = r"""
import json
from app.xray.config import XRayConfig
from app.db import GetDB
import os
path = os.environ.get('XRAY_JSON','/var/lib/marzban/xray_config.json')
print('path', path)
cfg = XRayConfig(path)
print('inbounds', [i.get('tag') for i in cfg.get('inbounds',[])])
print('inbounds_by_protocol keys', list(getattr(cfg,'inbounds_by_protocol',{}).keys()) if hasattr(cfg,'inbounds_by_protocol') else 'NOATTR')
# dump attrs
print('attrs', [a for a in dir(cfg) if 'inbound' in a.lower() or 'proto' in a.lower()])
try:
    new = cfg.include_db_users()
    for ib in new.get('inbounds',[]):
        clients = ((ib.get('settings') or {}).get('clients') or [])
        print('AFTER', ib.get('tag'), len(clients))
        if clients:
            print(' sample', clients[0])
            break
except Exception as e:
    import traceback; traceback.print_exc()
"""
Path("/tmp/inject_test.py").write_text(inject)
print(subprocess.check_output(
    "docker cp /tmp/inject_test.py marzban-marzban-1:/tmp/inject_test.py && "
    "docker exec -e PYTHONPATH=/code marzban-marzban-1 python3 /tmp/inject_test.py 2>&1",
    shell=True,
).decode()[-5000:])

conn.close()
print("DONE")
'''


def main() -> None:
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(
        "185.202.113.159",
        username="root",
        password="P0ia5pf1dySH^l~x",
        timeout=30,
        look_for_keys=False,
        allow_agent=False,
    )
    try:
        sftp = c.open_sftp()
        with sftp.file("/tmp/diag_clients.py", "w") as f:
            f.write(REMOTE)
        sftp.close()
        stdin, stdout, stderr = c.exec_command("python3 /tmp/diag_clients.py", timeout=180)
        stdout.channel.settimeout(180)
        print(stdout.read().decode("utf-8", "replace"))
        err = stderr.read().decode("utf-8", "replace")
        if err.strip():
            print("---STDERR---")
            print(err[-4000:])
    finally:
        c.close()


if __name__ == "__main__":
    main()
