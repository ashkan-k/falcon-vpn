#!/usr/bin/env python3
"""Fix dual Xray + empty Reality shortId in subscription links."""
from __future__ import annotations

import sys

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REMOTE = r"""
import json, sqlite3, subprocess, time, urllib.request
from pathlib import Path

print("=== xray pids before ===")
print(subprocess.check_output("ps -ef | grep -E '[x]ray' || true", shell=True).decode())
print(subprocess.check_output("ss -lntp | grep -E ':(443|2087)\\s' || true", shell=True).decode())

print("=== apache 4443 probe ===")
print(subprocess.check_output(
    "curl -skI https://127.0.0.1:4443/ -o /dev/null -w 'https4443:%{http_code}\\n' --max-time 5 || true; "
    "curl -sI http://127.0.0.1:4443/ -o /dev/null -w 'http4443:%{http_code}\\n' --max-time 5 || true; "
    "openssl s_client -connect 127.0.0.1:4443 -servername falconplus.ir </dev/null 2>/dev/null | head -20 || true",
    shell=True,
).decode())

print("=== hosts table cols ===")
conn = sqlite3.connect("/var/lib/marzban/db.sqlite3")
conn.row_factory = sqlite3.Row
print([r[1] for r in conn.execute("PRAGMA table_info(hosts)")])
for r in conn.execute("SELECT * FROM hosts WHERE inbound_tag IN ('VLESS_REALITY_443','VLESS_REALITY_2087')"):
    d = dict(r)
    print({k: d[k] for k in d if k in (
        'id','remark','address','port','inbound_tag','sni','host','security',
        'fingerprint','is_disabled','path','fragment_setting'
    ) or 'sid' in k.lower() or 'short' in k.lower()})

# Check if host has shortid somewhere in JSON-ish fields
print("=== full host 37/36/38 ===")
for hid in (36, 37, 38):
    r = conn.execute("SELECT * FROM hosts WHERE id=?", (hid,)).fetchone()
    if r:
        print(dict(r))

# Reality shortIds in config - ensure '' is included OR put preferred sid first
cfg_path = Path("/var/lib/marzban/xray_config.json")
cfg = json.loads(cfg_path.read_text())
for ib in cfg.get("inbounds", []):
    rs = (ib.get("streamSettings") or {}).get("realitySettings") or {}
    if not rs:
        continue
    sids = list(rs.get("shortIds") or [])
    print("before", ib.get("tag"), sids)
    # Keep preferred customer sid first; also allow empty for clients with blank sid
    preferred = ["aabbccddeeff0011", ""]
    new = []
    for s in preferred + sids:
        if s not in new:
            new.append(s)
    rs["shortIds"] = new
    print("after", ib.get("tag"), new)

# Ensure dest 443 is healthy local TLS
for ib in cfg.get("inbounds", []):
    if ib.get("tag") == "VLESS_REALITY_443":
        rs = ib["streamSettings"]["realitySettings"]
        rs["dest"] = "127.0.0.1:4443"
        rs["serverNames"] = ["falconplus.ir", "www.falconplus.ir"]
        print("443 dest/sni fixed", rs.get("dest"), rs.get("serverNames"))

cfg_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False))
Path("/var/lib/marzban/core.json").write_text(cfg_path.read_text())
print("wrote xray_config")

# Fix host SNI for 2087 - www.google.com with dest google is ok, but empty sid in links
# Marzban uses first shortId from inbound when host doesn't set one - need to check host model
print("=== marzban host shortid source ===")
print(subprocess.check_output(
    ["docker", "exec", "marzban-marzban-1", "sh", "-c",
     "grep -rn 'short' /code/app/subscription /code/app/models/host.py /code/app/db/models.py 2>/dev/null | head -40"]
).decode())

# Restart marzban cleanly - kill stray xray first
print("=== restart marzban container ===")
subprocess.check_call(["docker", "restart", "marzban-marzban-1"])
time.sleep(12)

# Kill any host-network stray xray outside container? check
print("=== xray pids after restart ===")
print(subprocess.check_output("ps -ef | grep -E '[x]ray' || true", shell=True).decode())
print(subprocess.check_output("ss -lntp | grep -E ':(443|2087)\\s' || true", shell=True).decode())

# If still dual, find parents
print(subprocess.check_output("ps -ef | grep -E '[x]ray|[m]arzban' | head -30 || true", shell=True).decode())

def token():
    data = b"username=ashkanamir&password=F%40lC0n%23Adm1n%212026"
    req = urllib.request.Request(
        "http://127.0.0.1:8000/api/admin/token",
        data=data,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    for i in range(30):
        try:
            return json.load(urllib.request.urlopen(req, timeout=20))["access_token"]
        except Exception:
            time.sleep(1)
    raise RuntimeError("no token")

tok = token()
# force core restart
req = urllib.request.Request(
    "http://127.0.0.1:8000/api/core/restart",
    data=b"{}",
    headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"},
    method="POST",
)
print("core restart", urllib.request.urlopen(req, timeout=60).read().decode())
time.sleep(5)

print("=== xray pids final ===")
print(subprocess.check_output("ps -ef | grep -E '[x]ray' || true", shell=True).decode())
print(subprocess.check_output("ss -lntp | grep -E ':(443|2087)\\s' || true", shell=True).decode())

# user links again
u = json.load(urllib.request.urlopen(urllib.request.Request(
    "http://127.0.0.1:8000/api/user/falcon_380721617_cloudtigerl",
    headers={"Authorization": "Bearer " + tok},
), timeout=20))
print("=== links after ===")
for L in (u.get("links") or []):
    print(L)

# Fix apache 4443 if needed
print("=== apache sites ===")
print(subprocess.check_output(
    "apachectl -S 2>&1 | head -40; ls /etc/apache2/sites-enabled/; "
    "grep -R '4443' /etc/apache2/ 2>/dev/null | head -20",
    shell=True,
).decode())

conn.close()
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
        with sftp.file("/tmp/fix_dual_xray_sid.py", "w") as f:
            f.write(REMOTE)
        sftp.close()
        stdin, stdout, stderr = c.exec_command("python3 /tmp/fix_dual_xray_sid.py", timeout=180)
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
