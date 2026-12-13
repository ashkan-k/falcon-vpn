#!/usr/bin/env python3
"""Fix Marzban not injecting VLESS clients into Xray."""
from __future__ import annotations

import sys

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REMOTE = r"""
import json, sqlite3, subprocess, time, urllib.request
from pathlib import Path

print("IP", subprocess.check_output("hostname -I", shell=True).decode().split()[0])

env = Path("/opt/marzban/.env").read_text()
print("ENV_XRAY")
xray_json = None
for line in env.splitlines():
    if line.strip().startswith("XRAY_JSON"):
        xray_json = line.split("=", 1)[1].strip().strip('"').strip("'")
        print(" ", line)
    elif "XRAY" in line and "PASSWORD" not in line.upper():
        print(" ", line)

cfg_path = Path("/var/lib/marzban/xray_config.json")
core_path = Path("/var/lib/marzban/core.json")
print("XRAY_JSON", xray_json)

for name, p in [("xray_config", cfg_path), ("core", core_path)]:
    c = json.loads(p.read_text())
    print(name, [(i.get("tag"), i.get("port"), i.get("protocol")) for i in c.get("inbounds", [])])

DB = "/var/lib/marzban/db.sqlite3"
conn = sqlite3.connect(DB)
conn.row_factory = sqlite3.Row
print("DB inbounds cols", [r[1] for r in conn.execute("PRAGMA table_info(inbounds)")])
for r in conn.execute("SELECT * FROM inbounds"):
    print("DB_IN", dict(r))
print("exclude_count", conn.execute("SELECT COUNT(*) c FROM exclude_inbounds_association").fetchone()["c"])
print("proxy_types", list(conn.execute("SELECT type, COUNT(*) c FROM proxies GROUP BY type")))
print("active_users", conn.execute("SELECT COUNT(*) c FROM users WHERE status='active'").fetchone()["c"])
db_tags = [r["tag"] for r in conn.execute("SELECT tag FROM inbounds")]
cfg = json.loads(cfg_path.read_text())
cfg_tags = [i.get("tag") for i in cfg.get("inbounds", [])]
print("db_tags", db_tags)
print("cfg_tags", cfg_tags)
print("mismatch", set(db_tags) ^ set(cfg_tags))
conn.close()

print(subprocess.check_output(
    "docker exec marzban-marzban-1 sed -n '380,460p' /code/app/xray/config.py",
    shell=True,
).decode())

print(subprocess.check_output(
    "docker exec marzban-marzban-1 sh -c \"grep -n 'XRayConfig\\|from_database\\|get_users\\|include' /code/app/xray/*.py | head -50\"",
    shell=True,
).decode())

# Sync config files Marzban might use
for ib in cfg.get("inbounds", []):
    ib.setdefault("settings", {})
    ib["settings"]["clients"] = []
    ib["settings"]["decryption"] = "none"
    # critical: protocol must be vless
    print("proto", ib.get("tag"), ib.get("protocol"))

text = json.dumps(cfg, ensure_ascii=False, indent=2)
cfg_path.write_text(text)
core_path.write_text(text)
if xray_json:
    Path(xray_json).write_text(text)
    print("wrote", xray_json)

subprocess.check_call(["docker", "restart", "marzban-marzban-1"])
time.sleep(15)

data = b"username=ashkanamir&password=F%40lC0n%23Adm1n%212026"

def token():
    req = urllib.request.Request(
        "http://127.0.0.1:8000/api/admin/token",
        data=data,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    return json.load(urllib.request.urlopen(req, timeout=20))["access_token"]

tok = None
for _ in range(40):
    try:
        tok = token()
        break
    except Exception:
        time.sleep(1)
assert tok

conn = sqlite3.connect(DB)
conn.row_factory = sqlite3.Row
print("DB inbounds AFTER:")
for r in conn.execute("SELECT * FROM inbounds"):
    print(" ", dict(r))
conn.close()

raw = urllib.request.urlopen(
    urllib.request.Request(
        "http://127.0.0.1:8000/api/core/config",
        headers={"Authorization": "Bearer " + tok},
    ),
    timeout=30,
).read().decode()
print("bytes", len(raw), "has_uuid", "777ced7d-1e17-4aea-930f-5c6312f229c6" in raw)
core = json.loads(raw)
if isinstance(core, str):
    core = json.loads(core)
for ib in core.get("inbounds", []):
    clients = ((ib.get("settings") or {}).get("clients") or [])
    print("RT", ib.get("tag"), "clients", len(clients))
    if clients[:1]:
        print(" sample", clients[0])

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
        with sftp.file("/tmp/fix_clients_inject.py", "w") as f:
            f.write(REMOTE)
        sftp.close()
        stdin, stdout, stderr = c.exec_command("python3 /tmp/fix_clients_inject.py", timeout=180)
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
