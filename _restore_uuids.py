#!/usr/bin/env python3
"""Restore VLESS UUIDs changed by normalize_sale_proxies from Marzban sqlite backup."""
from __future__ import annotations

import time
from pathlib import Path

import paramiko

HOST = "185.202.113.159"
pw_file = Path(r"E:\ashkanmasoumian-backup\_tmp_falcon_pw_ok.txt")
PASSWORD = pw_file.read_text(encoding="utf-8").strip() if pw_file.exists() else "P0ia5pf1dySH^l~x"


def connect() -> paramiko.SSHClient:
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    for i in range(5):
        try:
            c.connect(
                HOST,
                username="root",
                password=PASSWORD,
                timeout=30,
                banner_timeout=60,
                allow_agent=False,
                look_for_keys=False,
            )
            return c
        except Exception as exc:
            print("retry", i, exc)
            time.sleep(3)
    raise RuntimeError("ssh failed")


REMOTE = r'''
cd /root/falcon-bot && ./venv/bin/python - <<'PY'
import asyncio, json, os, sqlite3, sys
from dotenv import load_dotenv
load_dotenv('/root/falcon-bot/.env')
sys.path.insert(0, '/root/falcon-bot')
from marzban_api import MarzbanAPI, SALE_FLOW, SALE_INBOUND_TAGS

BAKS = [
    '/var/lib/marzban/db.sqlite3.bak-ios-20261208_072017',
    '/var/lib/marzban/db.sqlite3.bak-sni-20261207124708',
]
KNOWN = {
    'falcon_380721617_ashkantest': '5b9cdcf5-3671-497c-832a-ed0db4dfbf37',
}

def load_map(path: str) -> dict[str, str]:
    out = {}
    if not os.path.exists(path):
        return out
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    # discover schema
    tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    print('bak', path, 'tables', tables)
    if 'users' not in tables:
        con.close()
        return out
    cols = [r[1] for r in con.execute('PRAGMA table_info(users)')]
    print('users cols', cols)
    for row in con.execute('SELECT * FROM users'):
        d = dict(row)
        uname = d.get('username')
        proxies = d.get('proxies')
        if not uname or not proxies:
            continue
        if isinstance(proxies, (bytes, bytearray)):
            proxies = proxies.decode('utf-8', 'replace')
        try:
            pdata = json.loads(proxies) if isinstance(proxies, str) else proxies
        except Exception:
            continue
        vless = (pdata or {}).get('vless') or {}
        uid = None
        if isinstance(vless, dict):
            uid = vless.get('id')
        elif isinstance(vless, str):
            # sometimes stored as uuid string only
            uid = vless if len(vless) >= 32 else None
        if uname and uid:
            out[str(uname)] = str(uid)
    con.close()
    return out

# merge backups (newer bak first wins if already set)
restored_map = {}
for bak in reversed(BAKS):
    restored_map.update(load_map(bak))
restored_map.update(KNOWN)
print('backup_uuid_count', len(restored_map))
print('ashkantest_bak', restored_map.get('falcon_380721617_ashkantest'))

async def main():
    api = MarzbanAPI(
        os.getenv('MARZBAN_URL', 'http://127.0.0.1:8000'),
        os.getenv('MARZBAN_USERNAME', 'admin'),
        os.getenv('MARZBAN_PASSWORD', ''),
    )
    assert await api.login()
    await api._load_inbounds()
    users = await api.search_users('falcon_', limit=400)
    changed = same = missing_bak = failed = 0
    samples = []
    for u in users:
        uname = str(u.get('username') or '')
        if not uname.startswith('falcon_'):
            continue
        cur = (((u.get('proxies') or {}).get('vless') or {}).get('id'))
        want = restored_map.get(uname)
        if not want:
            missing_bak += 1
            continue
        if cur == want:
            same += 1
            continue
        payload = {
            'proxies': {'vless': {'id': want, 'flow': SALE_FLOW}},
            'inbounds': api.inbounds or {'vless': list(SALE_INBOUND_TAGS)},
        }
        resp = await api._request('PUT', f'/api/user/{uname}', json=payload)
        if resp.status_code == 200:
            changed += 1
            if len(samples) < 10:
                samples.append((uname, cur, want))
        else:
            failed += 1
            print('FAIL', uname, resp.status_code, resp.text[:200])
    # force ashkantest restore even if somehow skipped
    target = 'falcon_380721617_ashkantest'
    want = restored_map.get(target)
    data = await api.get_user(target)
    cur = (((data or {}).get('proxies') or {}).get('vless') or {}).get('id')
    print('ashkantest_now', cur, 'want', want, 'ok', cur == want)
    if data and want and cur != want:
        resp = await api._request('PUT', f'/api/user/{target}', json={
            'proxies': {'vless': {'id': want, 'flow': ''}},
            'inbounds': {'vless': ['VLESS_REALITY_443', 'VLESS_REALITY_2087']},
        })
        print('force_restore', resp.status_code, resp.text[:180])
        data = await api.get_user(target)
        cur = (((data or {}).get('proxies') or {}).get('vless') or {}).get('id')
        print('ashkantest_after', cur)
    print('summary changed=%s same=%s missing_bak=%s failed=%s' % (changed, same, missing_bak, failed))
    for s in samples:
        print(' sample', s)
    # show links
    data = await api.get_user(target)
    for link in (data or {}).get('links') or []:
        print('LINK', link[:170])
    await api.close()

asyncio.run(main())
PY
'''


def main() -> None:
    c = connect()
    stdin, stdout, stderr = c.exec_command(REMOTE, timeout=300)
    print(stdout.read().decode("utf-8", "replace"))
    err = stderr.read().decode("utf-8", "replace")
    if err.strip():
        print("STDERR:", err[-3000:])
    c.close()


if __name__ == "__main__":
    main()
