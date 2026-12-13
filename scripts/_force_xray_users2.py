#!/usr/bin/env python3
"""Diagnose core/config clients=0 and force restart."""
from __future__ import annotations

import sys
from pathlib import Path

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent

REMOTE = r"""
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

def api(method, path, tok, body=None, timeout=60):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(
        "http://127.0.0.1:8000" + path,
        data=data,
        headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"},
        method=method,
    )
    return urllib.request.urlopen(req, timeout=timeout).read().decode()

print("1) token")
tok = token()

print("2) core config before")
raw = api("GET", "/api/core/config", tok)
core = json.loads(raw)
if isinstance(core, str):
    core = json.loads(core)
for ib in core.get("inbounds", []):
    clients = ((ib.get("settings") or {}).get("clients") or [])
    print(" ", ib.get("tag"), "clients", len(clients))
print(" bytes", len(raw), "uuid", "777ced7d-1e17-4aea-930f-5c6312f229c6" in raw)

print("3) build with_users")
print(subprocess.check_output(["python3", "/tmp/remote_build_users.py"]).decode())

print("4) core.py router source")
print(subprocess.check_output(
    ["docker", "exec", "marzban-marzban-1", "sh", "-c",
     "grep -n 'config\\|restart\\|include' /code/app/routers/core.py | head -40"]
).decode())

print("5) operations include/restart")
print(subprocess.check_output(
    ["docker", "exec", "marzban-marzban-1", "sh", "-c",
     "grep -n 'include_db_users\\|def restart\\|core.config' /code/app/xray/operations.py | head -40"]
).decode())

print("6) POST /api/core/restart")
try:
    print(api("POST", "/api/core/restart", tok, timeout=90)[:300])
except Exception as e:
    print("err", type(e).__name__, e)

time.sleep(6)
tok = token()
raw = api("GET", "/api/core/config", tok)
core = json.loads(raw)
if isinstance(core, str):
    core = json.loads(core)
print("7) after API restart")
print(" bytes", len(raw), "uuid", "777ced7d-1e17-4aea-930f-5c6312f229c6" in raw)
for ib in core.get("inbounds", []):
    clients = ((ib.get("settings") or {}).get("clients") or [])
    print(" ", ib.get("tag"), "clients", len(clients))

print("8) cloudtigerl user")
print(subprocess.check_output(["python3", "/tmp/remote_check_user.py"]).decode())

print("DONE")
"""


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
        with sftp.file("/tmp/force_xray_users2.py", "w") as f:
            f.write(REMOTE)
        with sftp.file("/tmp/remote_build_users.py", "w") as f:
            f.write((HERE / "_remote_build_users.py").read_text(encoding="utf-8"))
        with sftp.file("/tmp/remote_check_user.py", "w") as f:
            f.write((HERE / "_remote_check_user.py").read_text(encoding="utf-8"))
        sftp.close()
        stdin, stdout, stderr = c.exec_command("python3 /tmp/force_xray_users2.py", timeout=200)
        stdout.channel.settimeout(200)
        print(stdout.read().decode("utf-8", "replace"))
        err = stderr.read().decode("utf-8", "replace")
        if err.strip():
            print("---STDERR---")
            print(err[-4000:])
    finally:
        c.close()


if __name__ == "__main__":
    main()
