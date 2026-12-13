#!/usr/bin/env python3
"""Check the subscription links clients receive + whether the 443 Reality fallback (apache:4443) works."""
from __future__ import annotations

import sys
from pathlib import Path

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HOST = "185.202.113.159"
pw_file = Path(r"E:\ashkanmasoumian-backup\_tmp_falcon_pw_ok.txt")
PASSWORD = pw_file.read_text(encoding="utf-8").strip() if pw_file.exists() else "P0ia5pf1dySH^l~x"

REMOTE = r'''
set -u
echo "===== 443 FALLBACK SANITY (plain TLS client hits apache through xray) ====="
printf "%-45s " "TLS to 127.0.0.1:443 SNI=falconplus.ir"
curl -sk -m 8 -o /dev/null --resolve falconplus.ir:443:127.0.0.1 -w "code=%{http_code} tls=%{time_appconnect} total=%{time_total}\n" https://falconplus.ir/ || echo FAIL
printf "%-45s " "TLS direct to apache 127.0.0.1:4443"
curl -sk -m 8 -o /dev/null -H 'Host: falconplus.ir' -w "code=%{http_code} tls=%{time_appconnect} total=%{time_total}\n" https://127.0.0.1:4443/ || echo FAIL
echo
echo "===== APACHE 4443 / PROXY PROTOCOL CONFIG ====="
apache2 -v | head -2
grep -rnE "4443|RemoteIPProxyProtocol|ProxyProtocol" /etc/apache2/ 2>/dev/null | head -20
echo "--- mod_remoteip loaded? ---"
apache2ctl -M 2>/dev/null | grep -i remoteip
echo
echo "===== APACHE ERROR LOG (4443 / proxy protocol) ====="
tail -30 /var/log/apache2/error.log 2>/dev/null
echo
echo "===== XRAY 443 INBOUND REJECTS? (warning log) ====="
docker logs --tail 200 marzban-marzban-1 2>&1 | grep -iE "reality|fallback|rejected|invalid|error" | tail -20
echo
echo "===== SUBSCRIPTION AS A CLIENT SEES IT ====="
python3 - <<'PY'
import sqlite3,json,re
con=sqlite3.connect("/var/lib/marzban/db.sqlite3"); con.row_factory=sqlite3.Row
cur=con.cursor()
cur.execute("select username,status,sub_updated_at,sub_revoked_at,expire,data_limit from users order by id limit 5")
rows=cur.fetchall()
print("sample users:", [(r["username"],r["status"]) for r in rows])
cur.execute("select key,value from system")
print("system:", cur.fetchall())
PY
echo "--- fetch one sub over loopback ---"
TOKEN=$(python3 -c "
import sqlite3
c=sqlite3.connect('/var/lib/marzban/db.sqlite3')
print(c.execute('select username from users order by id limit 1').fetchone()[0])")
echo "user=$TOKEN"
curl -s -m 10 "http://127.0.0.1:8000/sub/$TOKEN" | head -c 400
echo
echo "--- base64 decode + show link params (secrets masked) ---"
curl -s -m 10 "http://127.0.0.1:8000/sub/$TOKEN" | base64 -d 2>/dev/null | sed -E 's#(vless://|vmess://|trojan://)#\n\1#g' | grep -E "^vless://|^trojan://|^vmess://" | while read -r L; do
  echo "$L" | sed -E 's#//[^@]+@#//<uuid>@#; s#(pbk=)[^&#]+#\1<pbk>#; s#(sid=)[^&#]+#\1<sid>#' | cut -c1-260
done
echo
echo "--- json sub (ports/sni/flow as clients see them) ---"
curl -s -m 10 -H "Accept: application/json" "http://127.0.0.1:8000/sub/$TOKEN" | python3 -c "
import sys,json
try:
    d=json.load(sys.stdin)
except Exception as e:
    print('not json:', e); sys.exit()
for o in d.get('outbounds',[])[:6]:
    s=o.get('streamSettings',{}) or {}
    r=s.get('realitySettings',{}) or {}
    print(o.get('protocol'), o.get('tag'), '|', json.dumps({'vnext':[{k:v for k,v in v.items() if k!='users'} for v in (o.get('settings',{}) or {}).get('vnext',[])]})[:200], '| net',s.get('network'),'sec',s.get('security'),'sni',r.get('serverName'),'pbk',str(r.get('publicKey'))[:10],'sid',str(r.get('shortId'))[:8],'fp',r.get('fingerprint'))
"
'''

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(HOST, username="root", password=PASSWORD, timeout=30, look_for_keys=False, allow_agent=False)
stdin, stdout, stderr = c.exec_command("bash -s", timeout=180)
stdin.write(REMOTE)
stdin.channel.shutdown_write()
print(stdout.read().decode("utf-8", "replace"))
err = stderr.read().decode("utf-8", "replace")
if err.strip():
    print("--- STDERR ---")
    print(err[-3000:])
c.close()
