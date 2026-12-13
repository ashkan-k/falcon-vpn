#!/usr/bin/env python3
"""Emergency restore VLESS connectivity on Falcon VPS."""
from __future__ import annotations

import sys

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HOST = "185.202.113.159"
PASSWORD = "P0ia5pf1dySH^l~x"

REMOTE_PY = r'''
import json, sqlite3, subprocess, time, urllib.request
from pathlib import Path

UUID = "777ced7d-1e17-4aea-930f-5c6312f229c6"
PBK = "0q4r3BA0r7mJ4Sn5-Eyxrzsx_MxeHTU9ynZiFtXZ2Bc"
SID = "aabbccddeeff0011"

print("IP", subprocess.check_output("hostname -I", shell=True).decode().split()[0])
print("LISTEN", subprocess.check_output("ss -tlnp | grep -E ':443|:2087|:4443' || true", shell=True).decode())
print("XRAY", subprocess.check_output("pgrep -a xray || true", shell=True).decode())
print("DOCKER", subprocess.check_output("docker ps --format '{{.Names}} {{.Status}}' || true", shell=True).decode())
print("LOGS", subprocess.check_output("docker logs marzban-marzban-1 --tail 40 2>&1 || true", shell=True).decode()[-2500:])

data = b"username=ashkanamir&password=F%40lC0n%23Adm1n%212026"
req = urllib.request.Request("http://127.0.0.1:8000/api/admin/token", data=data, headers={"Content-Type":"application/x-www-form-urlencoded"}, method="POST")
tok = json.load(urllib.request.urlopen(req, timeout=20))["access_token"]

def api(method, path, body=None):
    raw = None if body is None else json.dumps(body).encode()
    r = urllib.request.Request("http://127.0.0.1:8000"+path, data=raw, method=method, headers={"Authorization":"Bearer "+tok, "Content-Type":"application/json"})
    with urllib.request.urlopen(r, timeout=60) as resp:
        b = resp.read()
        return json.loads(b) if b else None

s = api("GET", "/api/system")
print("online", s.get("online_users"), "active", s.get("users_active"))
u = api("GET", "/api/user/falcon_380721617_cloudtigerl")
print("user", u.get("status"), u.get("proxies"), u.get("inbounds"))
print("online_at", u.get("online_at"))

# verify public key from private via xray (non-interactive)
cfg = json.loads(Path("/var/lib/marzban/xray_config.json").read_text())
for ib in cfg.get("inbounds", []):
    rs = (ib.get("streamSettings") or {}).get("realitySettings") or {}
    priv = rs.get("privateKey") or ""
    print("IN", ib.get("tag"), "port", ib.get("port"), "dest", rs.get("dest"), "sids", rs.get("shortIds"))
    if priv:
        p = subprocess.run(["/var/lib/marzban/xray-core/xray", "x25519", "-i", priv], capture_output=True, text=True, timeout=5)
        print("x25519", (p.stdout or p.stderr or "").strip())
        print("link_pbk", PBK)
        print("sid_in_list", SID in (rs.get("shortIds") or []))

# runtime core config
core_raw = urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8000/api/core/config", headers={"Authorization":"Bearer "+tok}), timeout=30).read()
try:
    core = json.loads(core_raw)
    if isinstance(core, str):
        core = json.loads(core)
except Exception:
    core = json.loads(core_raw.decode())

print("runtime_inbounds", len(core.get("inbounds", [])))
for ib in core.get("inbounds", []):
    clients = ((ib.get("settings") or {}).get("clients") or [])
    flows = {}
    hit = None
    for cl in clients:
        f = cl.get("flow") or "EMPTY"
        flows[f] = flows.get(f, 0) + 1
        if cl.get("id") == UUID:
            hit = cl
    rs = (ib.get("streamSettings") or {}).get("realitySettings") or {}
    print("RT", ib.get("tag"), "port", ib.get("port"), "clients", len(clients), "flows", flows)
    print("  dest", rs.get("dest"), "sids", rs.get("shortIds"))
    print("  uuid_client", hit)

# DB flows
conn = sqlite3.connect("/var/lib/marzban/db.sqlite3")
flows = {}
for (settings,) in conn.execute("SELECT settings FROM proxies WHERE type='VLESS'"):
    st = json.loads(settings or "{}")
    f = st.get("flow") or "EMPTY"
    flows[f] = flows.get(f, 0) + 1
print("DB_FLOWS", flows)
conn.close()

# ===== FIX =====
# Ensure shortIds include the sid from user link
# Ensure dest local for 443
# Ensure all flows empty
# Force core restart via marzban

TS = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
bk = Path(f"/root/vpn-backup-emergency-{TS}")
bk.mkdir(exist_ok=True)
subprocess.check_call(["cp", "-a", "/var/lib/marzban/xray_config.json", str(bk/"xray_config.json")])
subprocess.check_call(["cp", "-a", "/var/lib/marzban/db.sqlite3", str(bk/"db.sqlite3")])

needed_sids = ["d6dca68da11bd51e", "1234567890abcdef", "1122334455667788", "aabbccddeeff0011"]
for ib in cfg.get("inbounds", []):
    ss = ib.setdefault("streamSettings", {})
    rs = ss.setdefault("realitySettings", {})
    if not rs:
        continue
    # merge short ids
    sids = list(dict.fromkeys([*(rs.get("shortIds") or []), *needed_sids]))
    sids = [s for s in sids if s]  # no empty
    rs["shortIds"] = sids
    if ib.get("tag") == "VLESS_REALITY_443":
        rs["dest"] = "127.0.0.1:4443"
        # serverNames must include falconplus.ir for website + client SNI
        names = list(rs.get("serverNames") or [])
        for n in ["falconplus.ir", "www.falconplus.ir"]:
            if n not in names:
                names.insert(0, n)
        rs["serverNames"] = names
    print("FIXED", ib.get("tag"), "dest", rs.get("dest"), "sids", rs.get("shortIds"))

# Only keep TCP reality inbounds
cfg["inbounds"] = [ib for ib in cfg["inbounds"] if ib.get("tag") in ("VLESS_REALITY_443", "VLESS_REALITY_2087")]

Path("/var/lib/marzban/xray_config.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=2))

# clear all flows in DB
conn = sqlite3.connect("/var/lib/marzban/db.sqlite3")
cur = conn.cursor()
n = 0
for rowid, settings in cur.execute("SELECT id, settings FROM proxies WHERE type='VLESS'"):
    st = json.loads(settings or "{}")
    if st.get("flow"):
        st["flow"] = ""
        cur.execute("UPDATE proxies SET settings=? WHERE id=?", (json.dumps(st), rowid))
        n += 1
conn.commit()
conn.close()
print("flows_cleared", n)

# ensure apache on 4443
print("apache", subprocess.check_output(["systemctl", "is-active", "apache2"]).decode().strip())
print(subprocess.check_output("ss -tlnp | grep 4443 || true", shell=True).decode())

# hard restart marzban
subprocess.check_call(["docker", "restart", "marzban-marzban-1"])
time.sleep(12)
for i in range(40):
    try:
        tok = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8000/api/admin/token", data=data, headers={"Content-Type":"application/x-www-form-urlencoded"}, method="POST"), timeout=10))["access_token"]
        break
    except Exception:
        time.sleep(1)

# also POST core restart if available
try:
    urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8000/api/core/restart", method="POST", headers={"Authorization":"Bearer "+tok}), timeout=30).read()
    print("core_restart_ok")
    time.sleep(5)
except Exception as e:
    print("core_restart_skip", e)

# re-fetch runtime
tok = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8000/api/admin/token", data=data, headers={"Content-Type":"application/x-www-form-urlencoded"}, method="POST"), timeout=10))["access_token"]
core_raw = urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8000/api/core/config", headers={"Authorization":"Bearer "+tok}), timeout=30).read()
core = json.loads(core_raw)
if isinstance(core, str):
    core = json.loads(core)
for ib in core.get("inbounds", []):
    clients = ((ib.get("settings") or {}).get("clients") or [])
    hit = next((c for c in clients if c.get("id")==UUID), None)
    rs = (ib.get("streamSettings") or {}).get("realitySettings") or {}
    flows = {}
    for c in clients:
        flows[c.get("flow") or "EMPTY"] = flows.get(c.get("flow") or "EMPTY", 0) + 1
    print("AFTER", ib.get("tag"), "clients", len(clients), "flows", flows, "uuid", hit)
    print("  dest", rs.get("dest"), "sid_ok", SID in (rs.get("shortIds") or []))

s = api("GET", "/api/system")
print("online_after", s.get("online_users"))
u = api("GET", "/api/user/falcon_380721617_cloudtigerl")
print("user_after", u.get("proxies"))
for L in u.get("links") or []:
    print("NEWLINK", L)

# site + ports
print(subprocess.check_output("ss -tlnp | grep -E ':443|:2087' || true", shell=True).decode())
print(subprocess.check_output("curl -skI --resolve falconplus.ir:443:127.0.0.1 https://falconplus.ir/ | head -3 || true", shell=True).decode())
print(subprocess.check_output("docker logs marzban-marzban-1 --tail 15 2>&1 || true", shell=True).decode()[-1200:])
print("DONE")
'''


def main() -> None:
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username="root", password=PASSWORD, timeout=30, look_for_keys=False, allow_agent=False)
    try:
        sftp = c.open_sftp()
        with sftp.file("/tmp/emergency_fix.py", "w") as f:
            f.write(REMOTE_PY)
        sftp.close()
        stdin, stdout, stderr = c.exec_command("python3 /tmp/emergency_fix.py", timeout=240)
        # read with channel timeout handling
        stdout.channel.settimeout(240)
        out = stdout.read().decode("utf-8", "replace")
        err = stderr.read().decode("utf-8", "replace")
        print(out)
        if err.strip():
            print("---STDERR---")
            print(err[-4000:])
    finally:
        c.close()


if __name__ == "__main__":
    main()
