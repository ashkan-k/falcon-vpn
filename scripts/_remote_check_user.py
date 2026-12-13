import sqlite3
import json

c = sqlite3.connect("/var/lib/marzban/db.sqlite3")
c.row_factory = sqlite3.Row
r = c.execute(
    """
SELECT u.id,u.username,u.status,p.settings,p.type
FROM users u JOIN proxies p ON u.id=p.user_id
WHERE u.username='falcon_380721617_cloudtigerl'
"""
).fetchone()
print(dict(r) if r else None)
print("exclude_info", list(c.execute("PRAGMA table_info(exclude_inbounds_association)")))
print(
    "exclude_rows",
    [dict(x) for x in c.execute("SELECT * FROM exclude_inbounds_association LIMIT 5")],
)
print(
    "hosts_vless",
    [
        dict(x)
        for x in c.execute(
            """
SELECT id,remark,address,port,inbound_tag,is_disabled,sni,fingerprint
FROM hosts
WHERE inbound_tag LIKE '%443%' OR inbound_tag LIKE '%2087%' OR inbound_tag LIKE '%VLESS%'
"""
        )
    ],
)
