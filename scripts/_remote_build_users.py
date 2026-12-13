import json
import sqlite3

path = "/var/lib/marzban/xray_config.json"
cfg = json.load(open(path))
for ib in cfg.get("inbounds", []):
    ib.setdefault("settings", {})
    ib["settings"]["clients"] = []
    if ib.get("protocol") == "vless":
        ib["settings"].setdefault("decryption", "none")

conn = sqlite3.connect("/var/lib/marzban/db.sqlite3")
conn.row_factory = sqlite3.Row
rows = conn.execute(
    """
SELECT users.id, users.username, lower(proxies.type) as type, proxies.settings
FROM users JOIN proxies ON users.id = proxies.user_id
WHERE users.status IN ('active','on_hold')
"""
).fetchall()
print("rows", len(rows))
by_type = {}
for r in rows:
    by_type.setdefault(r["type"], []).append(r)

for ib in cfg.get("inbounds", []):
    proto = (ib.get("protocol") or "").lower()
    if proto not in by_type:
        continue
    clients = ib["settings"]["clients"]
    for r in by_type[proto]:
        settings = r["settings"]
        if isinstance(settings, str):
            settings = json.loads(settings)
        clients.append({"email": "%s.%s" % (r["id"], r["username"]), **settings})
    print(ib.get("tag"), "clients", len(clients))

out = "/var/lib/marzban/xray_config.with_users.json"
json.dump(cfg, open(out, "w"), indent=2)
s = json.dumps(cfg)
print("uuid", "777ced7d-1e17-4aea-930f-5c6312f229c6" in s)
print("cloudtigerl", "cloudtigerl" in s)
print("wrote", out, "bytes", len(s))
