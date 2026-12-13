#!/usr/bin/env python3
"""Force Marzban to rebuild Xray config with DB users and verify."""
from __future__ import annotations

import sys

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REMOTE = r'''
import json, subprocess, time, urllib.request
from pathlib import Path

def token():
    data = b"username=ashkanamir&password=F%40lC0n%23Adm1n%212026"
    req = urllib.request.Request(
        "http://127.0.0.1:8000/api/admin/token",
        data=data,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    return json.load(urllib.request.urlopen(req, timeout=20))["access_token"]

def api(method, path, tok, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(
        "http://127.0.0.1:8000" + path,
        data=data,
        headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"},
        method=method,
    )
    return urllib.request.urlopen(req, timeout=60).read().decode()

tok = token()
print("=== POST /api/core/restart ===")
try:
    print(api("POST", "/api/core/restart", tok)[:500])
except Exception as e:
    print("restart err", e)

time.sleep(8)
tok = token()
raw = api("GET", "/api/core/config", tok)
core = json.loads(raw)
if isinstance(core, str):
    core = json.loads(core)
print("uuid?", "777ced7d-1e17-4aea-930f-5c6312f229c6" in raw, "bytes", len(raw))
for ib in core.get("inbounds", []):
    clients = ((ib.get("settings") or {}).get("clients") or [])
    print("RT", ib.get("tag"), "clients", len(clients))

# Also rebuild via python inside container and restart xray with that config
print("=== rebuild+apply inside container ===")
script = r"""
import json, os, time
from app.xray.config import XRayConfig
from app.xray import core as xray_core
from app import xray

path = os.environ.get('XRAY_JSON', '/var/lib/marzban/xray_config.json')
cfg = XRayConfig(path)
new = cfg.include_db_users()
counts = []
for ib in new.get('inbounds', []):
    clients = ((ib.get('settings') or {}).get('clients') or [])
    counts.append((ib.get('tag'), len(clients)))
print('counts', counts)
# find cloudtigerl
found = False
for ib in new.get('inbounds', []):
    for c in ((ib.get('settings') or {}).get('clients') or []):
        if 'cloudtigerl' in str(c.get('email','')) or c.get('id') == '777ced7d-1e17-4aea-930f-5c6312f229c6':
            print('FOUND', ib.get('tag'), c)
            found = True
print('found_cloudtigerl', found)

# apply via marzban xray restart
try:
    xray.core.restart(new)
    print('restarted via xray.core.restart')
except Exception as e:
    import traceback
    traceback.print_exc()
    # fallback: update global config and restart
    try:
        xray.config = new
        xray.core.restart(new)
        print('restarted after assign')
    except Exception as e2:
        traceback.print_exc()
"""
Path("/tmp/force_users.py").write_text(script)
print(subprocess.check_output(
    "docker cp /tmp/force_users.py marzban-marzban-1:/tmp/force_users.py && "
    "docker exec -e PYTHONPATH=/code marzban-marzban-1 python3 /tmp/force_users.py 2>&1",
    shell=True,
).decode()[-4000:])

time.sleep(5)
tok = token()
raw = api("GET", "/api/core/config", tok)
core = json.loads(raw)
if isinstance(core, str):
    core = json.loads(core)
print("=== AFTER FORCE ===")
print("uuid?", "777ced7d-1e17-4aea-930f-5c6312f229c6" in raw, "bytes", len(raw))
for ib in core.get("inbounds", []):
    clients = ((ib.get("settings") or {}).get("clients") or [])
    print("RT", ib.get("tag"), "clients", len(clients))
    if clients:
        # show cloudtigerl if present
        for c in clients:
            if "cloudtigerl" in str(c.get("email", "")):
                print("  cloudtigerl", c)

# system online
print("=== system ===")
print(api("GET", "/api/system", tok)[:800])

# check xray listening
print(subprocess.check_output("ss -lntp | grep -E ':443|:2087' || true", shell=True).decode())

# subscription for cloudtigerl
print("=== user cloudtigerl ===")
try:
    u = api("GET", "/api/user/falcon_380721617_cloudtigerl", tok)
    uj = json.loads(u)
    print("status", uj.get("status"), "proxies", uj.get("proxies"))
    print("links", uj.get("links"))
    print("sub", uj.get("subscription_url"))
except Exception as e:
    print(e)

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
        with sftp.file("/tmp/force_xray_users.py", "w") as f:
            f.write(REMOTE)
        sftp.close()
        stdin, stdout, stderr = c.exec_command("python3 /tmp/force_xray_users.py", timeout=180)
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
