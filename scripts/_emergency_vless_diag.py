#!/usr/bin/env python3
"""Emergency diagnose why all VLESS Reality pings are -1."""
from __future__ import annotations

import sys

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HOST = "185.202.113.159"
PASSWORD = "P0ia5pf1dySH^l~x"
UUID = "777ced7d-1e17-4aea-930f-5c6312f229c6"
PBK = "0q4r3BA0r7mJ4Sn5-Eyxrzsx_MxeHTU9ynZiFtXZ2Bc"
SID = "aabbccddeeff0011"

REMOTE = rf'''
set +e
echo ===ID===
hostname -I | awk '{{print $1}}'
echo ===LISTEN===
ss -tlnp | grep -E ':443|:2087|:4443|:8000'
echo ===XRAY===
pgrep -a xray
echo ===DOCKER===
docker ps --format '{{{{.Names}}}} {{{{.Status}}}}'
docker logs marzban-marzban-1 --tail 80 2>&1 | tail -80

python3 <<'PY'
import json, sqlite3, subprocess, urllib.request, base64, hashlib
from pathlib import Path

UUID="{UUID}"
PBK="{PBK}"
SID="{SID}"

# API
data=b"username=ashkanamir&password=F%40lC0n%23Adm1n%212026"
req=urllib.request.Request("http://127.0.0.1:8000/api/admin/token", data=data, headers={{"Content-Type":"application/x-www-form-urlencoded"}}, method="POST")
tok=json.load(urllib.request.urlopen(req, timeout=20))["access_token"]

def api(path):
    req=urllib.request.Request("http://127.0.0.1:8000"+path, headers={{"Authorization":"Bearer "+tok}})
    return json.load(urllib.request.urlopen(req, timeout=30))

s=api("/api/system")
print("system online", s.get("online_users"), "active", s.get("users_active"), "ver", s.get("version"))

u=api("/api/user/falcon_380721617_cloudtigerl")
print("user status", u.get("status"), "proxies", u.get("proxies"), "inbounds", u.get("inbounds"))
print("online_at", u.get("online_at"), "used", u.get("used_traffic"))
for L in u.get("links") or []:
    print("LINK", L[:220])

# DB proxy settings
conn=sqlite3.connect("/var/lib/marzban/db.sqlite3")
conn.row_factory=sqlite3.Row
row=conn.execute("SELECT p.settings, u.username FROM proxies p JOIN users u ON u.id=p.user_id WHERE u.username=?", ("falcon_380721617_cloudtigerl",)).fetchone()
print("DB settings", row["settings"] if row else None)

# Count flows
flows={{}}
for r in conn.execute("SELECT settings FROM proxies WHERE type='VLESS'"):
    st=json.loads(r["settings"] or "{{}}")
    f=st.get("flow") or "EMPTY"
    flows[f]=flows.get(f,0)+1
print("ALL_FLOWS", flows)

# Does UUID exist?
found=0
for r in conn.execute("SELECT settings FROM proxies WHERE type='VLESS'"):
    st=json.loads(r["settings"] or "{{}}")
    if st.get("id")==UUID:
        found+=1
        print("UUID_FOUND", st)
print("uuid_matches", found)
conn.close()

# xray_config template
cfg=json.load(open("/var/lib/marzban/xray_config.json"))
for ib in cfg.get("inbounds",[]):
    ss=ib.get("streamSettings") or {{}}
    rs=ss.get("realitySettings") or {{}}
    print("IN", ib.get("tag"), "port", ib.get("port"), "net", ss.get("network"), "sec", ss.get("security"))
    print("  dest", rs.get("dest"))
    print("  serverNames", rs.get("serverNames"))
    print("  shortIds", rs.get("shortIds"))
    print("  has_priv", bool(rs.get("privateKey")), "pub_in_cfg", (rs.get("publicKey") or "")[:24])
    priv=rs.get("privateKey") or ""
    # derive public from private using xray x25519 if available
    if priv:
        try:
            out=subprocess.check_output(["/var/lib/marzban/xray-core/xray", "x25519", "-i", priv], stderr=subprocess.STDOUT).decode()
            print("  x25519_out:\n"+out)
        except Exception as e:
            # older xray: xray x25519
            try:
                out=subprocess.check_output(["/var/lib/marzban/xray-core/xray", "x25519"], input=(priv+"\n").encode(), stderr=subprocess.STDOUT).decode()
                print("  x25519_alt:\n"+out)
            except Exception as e2:
                print("  x25519_err", e, e2)
    print("  expected_pbk", PBK)
    print("  sid_ok", SID in (rs.get("shortIds") or []))

# Try dump running config from marzban API if exists
try:
    req=urllib.request.Request("http://127.0.0.1:8000/api/core/config", headers={{"Authorization":"Bearer "+tok}})
    core=urllib.request.urlopen(req, timeout=30).read()
    # may be string json
    try:
        corej=json.loads(core)
    except Exception:
        corej=json.loads(core.decode())
    if isinstance(corej, str):
        corej=json.loads(corej)
    Path("/tmp/core_runtime.json").write_text(json.dumps(corej, indent=2)[:500000])
    print("runtime inbounds", len(corej.get("inbounds",[])))
    for ib in corej.get("inbounds",[]):
        clients=((ib.get("settings") or {{}}).get("clients") or [])
        flows={{}}
        has=False
        for cl in clients:
            f=cl.get("flow") or "EMPTY"
            flows[f]=flows.get(f,0)+1
            if cl.get("id")==UUID:
                has=True
                print("RUNTIME_CLIENT", ib.get("tag"), cl)
        print("RUNTIME", ib.get("tag"), "port", ib.get("port"), "clients", len(clients), "flows", flows, "uuid_present", has)
        rs=(ib.get("streamSettings") or {{}}).get("realitySettings") or {{}}
        print("  runtime dest", rs.get("dest"), "sids", rs.get("shortIds"), "pub", (rs.get("publicKey") or "")[:24])
except Exception as e:
    print("core_config_err", type(e).__name__, e)

# hosts
print("HOSTS", json.dumps(api("/api/hosts"), ensure_ascii=False)[:1500])

# apache 4443
print("4443", subprocess.check_output("ss -tlnp | grep 4443 || true", shell=True).decode())
print("curl4443", subprocess.check_output("curl -skI --resolve falconplus.ir:4443:127.0.0.1 https://falconplus.ir:4443/ | head -5 || true", shell=True).decode())
print("curl443", subprocess.check_output("curl -skI --resolve falconplus.ir:443:127.0.0.1 https://falconplus.ir/ | head -5 || true", shell=True).decode())
PY
'''

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(HOST, username="root", password=PASSWORD, timeout=30, look_for_keys=False, allow_agent=False)
# write remote without f-string brace hell
remote = REMOTE.replace("{UUID}", UUID).replace("{PBK}", PBK).replace("{SID}", SID)
# fix doubled braces for python - the REMOTE used {{ for format - actually I used rf''' with {{ which becomes { - good for remote python
# But UUID etc were in rf - already substituted. The {{ in REMOTE become single { in the string due to f-string... wait it's rf''' so {{ is literal {{ 
# Actually rf"{{" gives "{". Good.

sftp = c.open_sftp()
with sftp.file("/tmp/emergency_diag.sh", "w") as f:
    f.write(remote)
sftp.close()
stdin, stdout, stderr = c.exec_command("bash /tmp/emergency_diag.sh", timeout=120)
print(stdout.read().decode("utf-8", "replace"))
err = stderr.read().decode("utf-8", "replace")
if err.strip():
    print("---STDERR---")
    print(err[-4000:])
c.close()
