#!/usr/bin/env python3
import json, sys, urllib.request
import paramiko
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REMOTE = r'''
import json, urllib.request, subprocess, re, os, time
from pathlib import Path

data=b"username=ashkanamir&password=F%40lC0n%23Adm1n%212026"
tok=json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8000/api/admin/token",data=data,headers={"Content-Type":"application/x-www-form-urlencoded"},method="POST"),timeout=20))["access_token"]
raw=urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8000/api/core/config",headers={"Authorization":"Bearer "+tok}),timeout=30).read()
text=raw.decode("utf-8","replace")
print("config_bytes", len(text))
print("has_uuid", "777ced7d-1e17-4aea-930f-5c6312f229c6" in text)
print("has_clients_key", "clients" in text)
print("client_id_count", text.count('"id":'))
# parse
core=json.loads(text)
if isinstance(core,str):
    core=json.loads(core)
    text=json.dumps(core)
print("has_uuid_parsed", "777ced7d-1e17-4aea-930f-5c6312f229c6" in json.dumps(core))
for ib in core.get("inbounds",[]):
    clients=((ib.get("settings") or {}).get("clients") or [])
    print(ib.get("tag"), "clients_len", len(clients), "settings_keys", list((ib.get("settings") or {}).keys()))
    # maybe clients under different structure
    print(" settings_sample", str(ib.get("settings"))[:300])

# Check if Marzban stores generated config somewhere
for p in ["/var/lib/marzban/xray_config.json", "/tmp/xray*", "/var/lib/marzban/*.json"]:
    pass
print("files", subprocess.check_output("ls -la /var/lib/marzban | head -40", shell=True).decode())

# Inspect marzban python: how clients injected
out=subprocess.check_output("docker exec marzban-marzban-1 sh -c 'grep -n \"clients\" /code/app/xray/config.py /code/app/xray/operations.py 2>/dev/null | head -40'", shell=True).decode()
print(out)

# Force regenerate by touching a user update
import urllib.request as u
user=json.load(u.urlopen(u.Request("http://127.0.0.1:8000/api/user/falcon_380721617_cloudtigerl",headers={"Authorization":"Bearer "+tok}),timeout=20))
body={
  "proxies": {"vless": {"id": "777ced7d-1e17-4aea-930f-5c6312f229c6", "flow": ""}},
  "inbounds": user.get("inbounds"),
  "expire": user.get("expire"),
  "data_limit": user.get("data_limit"),
  "data_limit_reset_strategy": user.get("data_limit_reset_strategy") or "no_reset",
  "status": "active",
  "note": user.get("note"),
}
req=u.Request("http://127.0.0.1:8000/api/user/falcon_380721617_cloudtigerl", data=json.dumps(body).encode(), method="PUT", headers={"Authorization":"Bearer "+tok,"Content-Type":"application/json"})
try:
    resp=u.urlopen(req, timeout=30)
    print("user_put", resp.status)
except Exception as e:
    print("user_put_err", e)
    if hasattr(e,'read'):
        print(e.read().decode()[:500])

time.sleep(2)
raw2=urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8000/api/core/config",headers={"Authorization":"Bearer "+tok}),timeout=30).read().decode()
print("after_put has_uuid", "777ced7d-1e17-4aea-930f-5c6312f229c6" in raw2)
core2=json.loads(raw2)
if isinstance(core2,str): core2=json.loads(core2)
for ib in core2.get("inbounds",[]):
    clients=((ib.get("settings") or {}).get("clients") or [])
    print("AFTER", ib.get("tag"), len(clients))

# Look at exclude inbounds / users count active with vless
sys=json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8000/api/system",headers={"Authorization":"Bearer "+tok}),timeout=20))
print("system", {k:sys[k] for k in ["online_users","users_active","total_user"]})

# Check alembic / proxy inbounds association - maybe all users excluded?
import sqlite3
conn=sqlite3.connect("/var/lib/marzban/db.sqlite3")
print("tables", [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")])
print("inbounds", list(conn.execute("SELECT id,tag,protocol FROM inbounds")))
# exclude association
try:
    print("exclude_count", conn.execute("SELECT COUNT(*) FROM exclude_inbounds_association").fetchone())
    print("exclude_sample", list(conn.execute("SELECT * FROM exclude_inbounds_association LIMIT 10")))
except Exception as e:
    print("exclude_err", e)
try:
    print("proxies_count", conn.execute("SELECT COUNT(*) FROM proxies").fetchone())
    print("users_active", conn.execute("SELECT COUNT(*) FROM users WHERE status='active'").fetchone())
except Exception as e:
    print(e)

# hosts empty sid issue - Marzban may use random including empty from inbound
# Force hosts to not matter for sid; sid comes from inbound shortIds random choice
# Check share.py for sid selection
print(subprocess.check_output("docker exec marzban-marzban-1 sh -c 'grep -n short_id\\|shortId\\|sid /code/app/subscription/share.py /code/app/subscription/v2ray.py 2>/dev/null | head -40'", shell=True).decode())
print("DONE")
'''

c=paramiko.SSHClient(); c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect("185.202.113.159", username="root", password="P0ia5pf1dySH^l~x", timeout=30, look_for_keys=False, allow_agent=False)
sftp=c.open_sftp()
with sftp.file("/tmp/check_clients.py","w") as f:
    f.write(REMOTE)
sftp.close()
stdin,stdout,stderr=c.exec_command("python3 /tmp/check_clients.py", timeout=120)
stdout.channel.settimeout(120)
print(stdout.read().decode("utf-8","replace"))
err=stderr.read().decode("utf-8","replace")
if err.strip():
    print("---STDERR---\n", err[-3000:])
c.close()
