#!/usr/bin/env python3
from __future__ import annotations

import time
from pathlib import Path

import paramiko

HOST = "185.202.113.159"
pw_file = Path(r"E:\ashkanmasoumian-backup\_tmp_falcon_pw_ok.txt")
PASSWORD = pw_file.read_text(encoding="utf-8").strip() if pw_file.exists() else "P0ia5pf1dySH^l~x"


def connect() -> paramiko.SSHClient:
    last = None
    for i in range(10):
        try:
            c = paramiko.SSHClient()
            c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            c.connect(
                HOST,
                username="root",
                password=PASSWORD,
                timeout=40,
                banner_timeout=90,
                auth_timeout=40,
                allow_agent=False,
                look_for_keys=False,
            )
            tr = c.get_transport()
            if tr:
                tr.set_keepalive(10)
            return c
        except Exception as exc:
            last = exc
            print("connect", i + 1, exc)
            time.sleep(4 + i)
    raise RuntimeError(last)


def run(c: paramiko.SSHClient, cmd: str, timeout: int = 240) -> str:
    stdin, stdout, stderr = c.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode("utf-8", "replace")
    err = stderr.read().decode("utf-8", "replace")
    if err.strip():
        out += "\nSTDERR:\n" + err[-3000:]
    return out


def main() -> None:
    # Compact one-shot restore — no file upload
    remote = r'''
cd /root/falcon-bot && ./venv/bin/python -c '
import asyncio, json, os, re, sqlite3, sys
from dotenv import load_dotenv
load_dotenv("/root/falcon-bot/.env")
sys.path.insert(0, "/root/falcon-bot")
from marzban_api import MarzbanAPI, SALE_FLOW, SALE_INBOUND_TAGS

BAKS=["/var/lib/marzban/db.sqlite3.bak-ios-20261208_072017","/var/lib/marzban/db.sqlite3.bak-sni-20261207124708"]
KNOWN={"falcon_380721617_ashkantest":"5b9cdcf5-3671-497c-832a-ed0db4dfbf37"}

def load_map(path):
    out={}
    if not os.path.exists(path):
        return out
    con=sqlite3.connect(path); con.row_factory=sqlite3.Row
    q="SELECT u.username AS username, p.settings AS settings, p.type AS ptype FROM proxies p JOIN users u ON u.id=p.user_id"
    for row in con.execute(q):
        if str(row["ptype"] or "").lower()!="vless":
            continue
        settings=row["settings"]
        if isinstance(settings,(bytes,bytearray)):
            settings=settings.decode("utf-8","replace")
        try:
            data=json.loads(settings) if isinstance(settings,str) else settings
        except Exception:
            continue
        uid=(data or {}).get("id") if isinstance(data,dict) else None
        if row["username"] and uid:
            out[str(row["username"])]=str(uid)
    con.close(); print("loaded", path, len(out)); return out

restored={}
for bak in reversed(BAKS):
    restored.update(load_map(bak))
for botdb in ("/root/data/bot.db","/root/db-backups/bot_20261209_111845.db"):
    if not os.path.exists(botdb):
        continue
    con=sqlite3.connect(botdb)
    for (name,) in con.execute("SELECT name FROM sqlite_master WHERE type=\"table\""):
        cols=[r[1] for r in con.execute(f"PRAGMA table_info({name})")]
        for col in cols:
            try:
                for (val,) in con.execute(f"SELECT {col} FROM {name} WHERE typeof({col})=\"text\" AND {col} LIKE \"vless://%\" LIMIT 500"):
                    m=re.search(r"vless://([0-9a-fA-F-]{36})@", val or "")
                    m2=re.search(r"falcon_\d+_[a-z0-9_]+", val or "")
                    if m and m2:
                        restored.setdefault(m2.group(0), m.group(1))
            except Exception:
                pass
    con.close()
restored.update(KNOWN)
print("total_map", len(restored))

async def main():
    api=MarzbanAPI(os.getenv("MARZBAN_URL","http://127.0.0.1:8000"), os.getenv("MARZBAN_USERNAME","admin"), os.getenv("MARZBAN_PASSWORD",""))
    assert await api.login(); await api._load_inbounds()
    users=await api.search_users("falcon_", limit=400)
    changed=same=missing=failed=0
    for u in users:
        uname=str(u.get("username") or "")
        if not uname.startswith("falcon_"):
            continue
        cur=(((u.get("proxies") or {}).get("vless") or {}).get("id"))
        want=restored.get(uname)
        if not want:
            missing+=1; print("missing", uname); continue
        if cur==want:
            same+=1; continue
        payload={"proxies":{"vless":{"id":want,"flow":SALE_FLOW}},"inbounds":api.inbounds or {"vless":list(SALE_INBOUND_TAGS)}}
        resp=await api._request("PUT", f"/api/user/{uname}", json=payload)
        if resp.status_code==200:
            changed+=1; print("restored", uname)
        else:
            failed+=1; print("FAIL", uname, resp.status_code, resp.text[:120])
    print("summary changed=%s same=%s missing=%s failed=%s"%(changed,same,missing,failed))
    data=await api.get_user("falcon_380721617_ashkantest")
    print("ashkantest", ((data or {}).get("proxies") or {}).get("vless"))
    for link in (data or {}).get("links") or []:
        if ":443" in link:
            print("443", "vision" if "vision" in link else "novision", link[:140]); break
    await api.close()
asyncio.run(main())
'
'''
    c = connect()
    print("=== CHECK PREV FILE / STATUS ===")
    print(run(c, "systemctl is-active falcon-bot; ls -la /tmp/restore_uuids_remote.py 2>/dev/null || echo nofile; curl -sS -o /dev/null -w 'marzban:%{http_code}\\n' --max-time 8 http://127.0.0.1:8000/dashboard/ || true"))

    print("=== RESTORE ===")
    print(run(c, remote, timeout=300))
    c.close()


if __name__ == "__main__":
    main()
