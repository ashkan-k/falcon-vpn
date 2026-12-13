#!/usr/bin/env python3
"""Verify live Xray has users + Reality keys match customer link."""
from __future__ import annotations

import sys
from pathlib import Path

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent

REMOTE_CHECK = r"""
import json, subprocess, socket, ssl, time, urllib.request
from pathlib import Path

# 1) Dump running config by asking Marzban process via a small injected helper
# Use docker exec to call xray API (dokodemo) - need api port from config
cfg = json.load(open("/var/lib/marzban/xray_config.json"))
print("=== FILE Reality ===")
for ib in cfg.get("inbounds", []):
    ss = ib.get("streamSettings") or {}
    rs = ss.get("realitySettings") or {}
    print(ib.get("tag"), "port", ib.get("port"),
          "security", ss.get("security"),
          "dest", rs.get("dest"),
          "serverNames", rs.get("serverNames"),
          "shortIds", rs.get("shortIds"),
          "privateKey", (rs.get("privateKey") or "")[:16] + "...",
          "clients_in_file", len(((ib.get("settings") or {}).get("clients") or [])))

# Derive public key from private key using xray x25519
print("=== derive pbk ===")
for ib in cfg.get("inbounds", []):
    rs = (ib.get("streamSettings") or {}).get("realitySettings") or {}
    pk = rs.get("privateKey")
    if not pk:
        continue
    out = subprocess.check_output(
        ["docker", "exec", "marzban-marzban-1", "sh", "-c",
         f"/var/lib/marzban/xray-core/xray x25519 -i '{pk}'"],
        stderr=subprocess.STDOUT,
    ).decode()
    print(ib.get("tag"), out.strip())

EXPECTED_PBK = "0q4r3BA0r7mJ4Sn5-Eyxrzsx_MxeHTU9ynZiFtXZ2Bc"
EXPECTED_SID = "aabbccddeeff0011"
EXPECTED_UUID = "777ced7d-1e17-4aea-930f-5c6312f229c6"
print("expected pbk", EXPECTED_PBK)
print("expected sid", EXPECTED_SID)

# 2) Get live clients via restart-generated dump: patch DEBUG or write from inside app
# Use python inside container to rebuild and count, and also query HandlerService if possible
script = r'''
import json, os, sys, socket, struct
sys.path.insert(0, "/code")
from app.xray.config import XRayConfig
path = os.environ.get("XRAY_JSON", "/var/lib/marzban/xray_config.json")
cfg = XRayConfig(path)
live = cfg.include_db_users()
# write dump for inspection
open("/var/lib/marzban/_live_dump.json","w").write(live.to_json(indent=2))
for ib in live.get("inbounds", []):
    clients = ((ib.get("settings") or {}).get("clients") or [])
    print("TAG", ib.get("tag"), "clients", len(clients))
    hit = [c for c in clients if c.get("id") == "777ced7d-1e17-4aea-930f-5c6312f229c6"]
    if hit:
        print(" CLOUDTIGERL", hit[0])
# also print reality
for ib in live.get("inbounds", []):
    if ib.get("tag") == "API_INBOUND":
        print("API", ib.get("listen"), ib.get("port"))
    rs = ((ib.get("streamSettings") or {}).get("realitySettings") or {})
    if rs:
        print("REALITY", ib.get("tag"), "dest", rs.get("dest"), "sni", rs.get("serverNames"), "sid", rs.get("shortIds"))
'''
Path("/tmp/dump_live.py").write_text(script)
print("=== include_db_users dump ===")
print(subprocess.check_output(
    "docker cp /tmp/dump_live.py marzban-marzban-1:/tmp/dump_live.py && "
    "docker exec -e PYTHONPATH=/code marzban-marzban-1 python3 /tmp/dump_live.py 2>&1",
    shell=True,
).decode())

# 3) Confirm xray process and ports
print("=== ports ===")
print(subprocess.check_output("ss -lntp | grep -E ':(443|2087|4443|8000)\\s' || true", shell=True).decode())

# 4) Apache on 4443?
print("=== curl dest ===")
print(subprocess.check_output(
    "curl -skI --resolve falconplus.ir:4443:127.0.0.1 https://falconplus.ir:4443/ -o /dev/null -w '4443:%{http_code}\\n' || true; "
    "curl -skI https://falconplus.ir/ -o /dev/null -w '443site:%{http_code}\\n' || true; "
    "curl -sI http://127.0.0.1:4443/ -o /dev/null -w '4443http:%{http_code}\\n' || true",
    shell=True,
).decode())

# 5) TCP connect to 443 from localhost
import socket as S
for port in (443, 2087):
    s = S.socket()
    s.settimeout(3)
    try:
        s.connect(("127.0.0.1", port))
        print(f"tcp {port} OK")
    except Exception as e:
        print(f"tcp {port} FAIL", e)
    finally:
        s.close()

# 6) Compare pbk from x25519 vs expected
print("=== pbk match check ===")
dump = json.load(open("/var/lib/marzban/_live_dump.json"))
# get private key and compare via earlier output

# 7) Try to query xray stats for user
print("=== system api ===")
data = b"username=ashkanamir&password=F%40lC0n%23Adm1n%212026"
req = urllib.request.Request(
    "http://127.0.0.1:8000/api/admin/token",
    data=data,
    headers={"Content-Type": "application/x-www-form-urlencoded"},
    method="POST",
)
tok = json.load(urllib.request.urlopen(req, timeout=20))["access_token"]
sysinfo = urllib.request.urlopen(urllib.request.Request(
    "http://127.0.0.1:8000/api/system",
    headers={"Authorization": "Bearer " + tok},
), timeout=20).read().decode()
print(sysinfo[:600])

u = urllib.request.urlopen(urllib.request.Request(
    "http://127.0.0.1:8000/api/user/falcon_380721617_cloudtigerl",
    headers={"Authorization": "Bearer " + tok},
), timeout=20).read().decode()
uj = json.loads(u)
print("user status", uj.get("status"))
print("links:")
for L in (uj.get("links") or []):
    print(" ", L[:200])
print("flow in proxies", uj.get("proxies"))

# 8) docker logs for rejected / reality
print("=== recent xray-ish logs ===")
print(subprocess.check_output(
    "docker logs marzban-marzban-1 --tail 80 2>&1 | grep -iE 'error|fail|reject|reality|started|config' | tail -40",
    shell=True,
).decode())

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
        with sftp.file("/tmp/verify_live_xray.py", "w") as f:
            f.write(REMOTE_CHECK)
        sftp.close()
        stdin, stdout, stderr = c.exec_command("python3 /tmp/verify_live_xray.py", timeout=120)
        stdout.channel.settimeout(120)
        print(stdout.read().decode("utf-8", "replace"))
        err = stderr.read().decode("utf-8", "replace")
        if err.strip():
            print("---STDERR---")
            print(err[-3000:])
    finally:
        c.close()


if __name__ == "__main__":
    main()
