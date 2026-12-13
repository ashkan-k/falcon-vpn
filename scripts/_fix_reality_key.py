#!/usr/bin/env python3
"""Verify/fix Reality privateKey vs client pbk mismatch."""
from __future__ import annotations

import sys

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REMOTE = r"""
import json, subprocess, time, urllib.request
from pathlib import Path

EXPECTED_PBK = "0q4r3BA0r7mJ4Sn5-Eyxrzsx_MxeHTU9ynZiFtXZ2Bc"
GOOD_PRIV = "wEC7F3SplFqn6iReijMliskpgFqVKsudDEyfkX7CnFs"
BAD_PRIV = "wEC7F3SplFqn6iReijMliskpgFqVKsudDEyfkX7CnBs"

def x25519(priv):
    out = subprocess.check_output(
        ["docker", "exec", "marzban-marzban-1", "sh", "-c",
         f"/var/lib/marzban/xray-core/xray x25519 -i '{priv}'"],
        stderr=subprocess.STDOUT,
    ).decode()
    return out.strip()

print("GOOD", x25519(GOOD_PRIV))
print("BAD ", x25519(BAD_PRIV))

cfg_path = Path("/var/lib/marzban/xray_config.json")
cfg = json.loads(cfg_path.read_text())
for ib in cfg.get("inbounds", []):
    rs = (ib.get("streamSettings") or {}).get("realitySettings") or {}
    if not rs:
        continue
    print("FILE", ib.get("tag"), "priv", rs.get("privateKey"), "pubField", rs.get("publicKey"))

# Force correct private key that matches customer pbk
changed = False
for ib in cfg.get("inbounds", []):
    rs = (ib.get("streamSettings") or {}).get("realitySettings")
    if not rs:
        continue
    if rs.get("privateKey") != GOOD_PRIV:
        print("FIXING privateKey on", ib.get("tag"), rs.get("privateKey"), "->", GOOD_PRIV)
        rs["privateKey"] = GOOD_PRIV
        changed = True
    # publicKey field: some xray versions use it; keep matching
    rs["publicKey"] = EXPECTED_PBK
    # shortIds: put aabbccddeeff0011 first for old customer links + empty for blank
    rs["shortIds"] = ["aabbccddeeff0011", "", "d6dca68da11bd51e", "1234567890abcdef", "1122334455667788"]
    if ib.get("tag") == "VLESS_REALITY_443":
        rs["dest"] = "127.0.0.1:4443"
        rs["xver"] = 1
        rs["serverNames"] = ["falconplus.ir", "www.falconplus.ir"]
    if ib.get("tag") == "VLESS_REALITY_2087":
        rs["dest"] = "www.google.com:443"
        rs["xver"] = 0
        rs["serverNames"] = ["www.google.com", "google.com", "falconplus.ir", "www.falconplus.ir"]

cfg_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False))
Path("/var/lib/marzban/core.json").write_text(cfg_path.read_text())
print("changed", changed)

# restart core
def token():
    data = b"username=ashkanamir&password=F%40lC0n%23Adm1n%212026"
    req = urllib.request.Request(
        "http://127.0.0.1:8000/api/admin/token",
        data=data,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    return json.load(urllib.request.urlopen(req, timeout=20))["access_token"]

tok = token()
req = urllib.request.Request(
    "http://127.0.0.1:8000/api/core/restart",
    data=b"{}",
    headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"},
    method="POST",
)
print("restart", urllib.request.urlopen(req, timeout=60).read().decode())
time.sleep(5)

cfg2 = json.loads(cfg_path.read_text())
for ib in cfg2.get("inbounds", []):
    rs = (ib.get("streamSettings") or {}).get("realitySettings") or {}
    if rs:
        print("NOW", ib.get("tag"), "priv", rs.get("privateKey"), "sid", rs.get("shortIds"), "xver", rs.get("xver"), "dest", rs.get("dest"))

# verify derive matches expected
priv = None
for ib in cfg2.get("inbounds", []):
    rs = (ib.get("streamSettings") or {}).get("realitySettings") or {}
    if rs.get("privateKey"):
        priv = rs["privateKey"]
        break
out = x25519(priv)
print("DERIVE", out)
print("MATCH", EXPECTED_PBK in out)

print(subprocess.check_output(
    "curl -skI https://falconplus.ir/ -o /dev/null -w 'site:%{http_code}\\n' --max-time 15; "
    "ss -lntp | grep -E ':(443|2087)\\s'; "
    "ps -ef | grep '[x]ray' | grep -v defunct",
    shell=True,
).decode())

# live dump clients count
script = (
    "import os,sys; sys.path.insert(0,'/code'); from app.xray.config import XRayConfig;\n"
    "c=XRayConfig(os.environ.get('XRAY_JSON','/var/lib/marzban/xray_config.json')).include_db_users();\n"
    "print([(i.get('tag'), len((i.get('settings') or {}).get('clients') or [])) for i in c.get('inbounds',[])])\n"
)
Path("/tmp/cnt2.py").write_text(script)
print(subprocess.check_output(
    "docker cp /tmp/cnt2.py marzban-marzban-1:/tmp/cnt2.py && docker exec -e PYTHONPATH=/code marzban-marzban-1 python3 /tmp/cnt2.py",
    shell=True,
).decode())

u = json.load(urllib.request.urlopen(urllib.request.Request(
    "http://127.0.0.1:8000/api/user/falcon_380721617_cloudtigerl",
    headers={"Authorization": "Bearer " + tok},
), timeout=20))
print("BEST_LINK_443:")
for L in u.get("links") or []:
    if ":443?" in L and "falconplus.ir:443" in L:
        print(L)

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
        with sftp.file("/tmp/fix_reality_key.py", "w") as f:
            f.write(REMOTE)
        sftp.close()
        stdin, stdout, stderr = c.exec_command("python3 /tmp/fix_reality_key.py", timeout=120)
        stdout.channel.settimeout(120)
        print(stdout.read().decode("utf-8", "replace"))
        err = stderr.read().decode("utf-8", "replace")
        if err.strip():
            print("---STDERR---")
            print(err[-2000:])
    finally:
        c.close()


if __name__ == "__main__":
    main()
