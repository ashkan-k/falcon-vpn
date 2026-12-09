#!/usr/bin/env python3
"""Run on server: restore VLESS UUIDs from Marzban sqlite backups."""
from __future__ import annotations

import asyncio
import json
import os
import re
import sqlite3
import sys

from dotenv import load_dotenv

load_dotenv("/root/falcon-bot/.env")
sys.path.insert(0, "/root/falcon-bot")
from marzban_api import SALE_FLOW, SALE_INBOUND_TAGS, MarzbanAPI  # noqa: E402

BAKS = [
    "/var/lib/marzban/db.sqlite3.bak-ios-20261208_072017",
    "/var/lib/marzban/db.sqlite3.bak-sni-20261207124708",
]
KNOWN = {
    "falcon_380721617_ashkantest": "5b9cdcf5-3671-497c-832a-ed0db4dfbf37",
}


def load_map(path: str) -> dict[str, str]:
    out: dict[str, str] = {}
    if not os.path.exists(path):
        return out
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    cols = [r[1] for r in con.execute("PRAGMA table_info(proxies)")]
    print("proxies cols", path, cols)
    q = (
        "SELECT u.username AS username, p.settings AS settings, p.type AS ptype "
        "FROM proxies p JOIN users u ON u.id = p.user_id"
    )
    for row in con.execute(q):
        if str(row["ptype"] or "").lower() != "vless":
            continue
        settings = row["settings"]
        if isinstance(settings, (bytes, bytearray)):
            settings = settings.decode("utf-8", "replace")
        try:
            data = json.loads(settings) if isinstance(settings, str) else settings
        except Exception:
            continue
        uid = (data or {}).get("id") if isinstance(data, dict) else None
        uname = row["username"]
        if uname and uid:
            out[str(uname)] = str(uid)
    con.close()
    print("loaded", path, len(out))
    return out


def load_from_botdb() -> dict[str, str]:
    out: dict[str, str] = {}
    for botdb in ("/root/data/bot.db", "/root/db-backups/bot_20261209_111845.db"):
        if not os.path.exists(botdb):
            continue
        con = sqlite3.connect(botdb)
        try:
            tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")]
            for t in tables:
                cols = [r[1] for r in con.execute(f"PRAGMA table_info({t})")]
                for c in cols:
                    try:
                        rows = con.execute(
                            f"SELECT {c} FROM {t} WHERE typeof({c})='text' AND {c} LIKE 'vless://%' LIMIT 500"
                        )
                        for (val,) in rows:
                            m = re.search(r"vless://([0-9a-fA-F-]{36})@", val or "")
                            m2 = re.search(r"falcon_\d+_[a-z0-9_]+", val or "")
                            if m and m2:
                                out.setdefault(m2.group(0), m.group(1))
                    except Exception:
                        pass
        finally:
            con.close()
    print("botdb_map", len(out))
    return out


async def main() -> None:
    restored_map: dict[str, str] = {}
    for bak in reversed(BAKS):
        restored_map.update(load_map(bak))
    restored_map.update(load_from_botdb())
    restored_map.update(KNOWN)
    print("total_map", len(restored_map))

    api = MarzbanAPI(
        os.getenv("MARZBAN_URL", "http://127.0.0.1:8000"),
        os.getenv("MARZBAN_USERNAME", "admin"),
        os.getenv("MARZBAN_PASSWORD", ""),
    )
    assert await api.login()
    await api._load_inbounds()
    users = await api.search_users("falcon_", limit=400)
    changed = same = missing = failed = 0
    for u in users:
        uname = str(u.get("username") or "")
        if not uname.startswith("falcon_"):
            continue
        cur = (((u.get("proxies") or {}).get("vless") or {}).get("id"))
        want = restored_map.get(uname)
        if not want:
            missing += 1
            print("missing_bak", uname, "cur", cur)
            continue
        if cur == want:
            same += 1
            continue
        payload = {
            "proxies": {"vless": {"id": want, "flow": SALE_FLOW}},
            "inbounds": api.inbounds or {"vless": list(SALE_INBOUND_TAGS)},
        }
        resp = await api._request("PUT", f"/api/user/{uname}", json=payload)
        if resp.status_code == 200:
            changed += 1
            print("restored", uname)
        else:
            failed += 1
            print("FAIL", uname, resp.status_code, resp.text[:160])
    print(
        "summary changed=%s same=%s missing=%s failed=%s"
        % (changed, same, missing, failed)
    )
    data = await api.get_user("falcon_380721617_ashkantest")
    cur = (((data or {}).get("proxies") or {}).get("vless") or {})
    print("ashkantest", cur)
    for link in (data or {}).get("links") or []:
        if ":443" in link:
            print("443", "vision" if "vision" in link else "novision", link[:150])
            break
    await api.close()


if __name__ == "__main__":
    asyncio.run(main())
