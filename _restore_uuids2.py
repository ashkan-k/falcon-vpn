#!/usr/bin/env python3
from __future__ import annotations

import time
from pathlib import Path

import paramiko

HOST = "185.202.113.159"
pw_file = Path(r"E:\ashkanmasoumian-backup\_tmp_falcon_pw_ok.txt")
PASSWORD = pw_file.read_text(encoding="utf-8").strip() if pw_file.exists() else "P0ia5pf1dySH^l~x"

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
    cols = [r[1] for r in con.execute('PRAGMA table_info(proxies)')]
    print('proxies cols', path, cols)
    # typical: user_id, type, settings(json with id/flow)
    q = '''
    SELECT u.username AS username, p.settings AS settings, p.type AS ptype
    FROM proxies p JOIN users u ON u.id = p.user_id
    '''
    for row in con.execute(q):
        if str(row['ptype'] or '').lower() != 'vless':
            continue
        settings = row['settings']
        if isinstance(settings, (bytes, bytearray)):
            settings = settings.decode('utf-8', 'replace')
        try:
            data = json.loads(settings) if isinstance(settings, str) else settings
        except Exception:
            continue
        uid = (data or {}).get('id') if isinstance(data, dict) else None
        uname = row['username']
        if uname and uid:
            out[str(uname)] = str(uid)
    con.close()
    print('loaded', path, len(out))
    return out

restored_map = {}
for bak in reversed(BAKS):
    restored_map.update(load_map(bak))
# also pull from CURRENT db for users whose uuid somehow stayed? no - we need OLD
# and from bot.db stored links if any
import re
for botdb in ('/root/data/bot.db', '/root/db-backups/bot_20261209_111845.db'):
    if not os.path.exists(botdb):
        continue
    con = sqlite3.connect(botdb)
    try:
        tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        for t in tables:
            cols = [r[1] for r in con.execute(f'PRAGMA table_info({t})')]
            text_cols = [c for c in cols if c.lower() in ('link','config','vless','subscription','note','message','direct_link','config_link')]
            # brute: any text column that may hold vless
            for c in cols:
                try:
                    for (val,) in con.execute(f'SELECT {c} FROM {t} WHERE typeof({c})=\"text\" AND {c} LIKE \"vless://%\" LIMIT 500'):
                        m = re.search(r'vless://([0-9a-fA-F-]{36})@', val or '')
                        # username often in fragment
                        m2 = re.search(r'falcon_\d+_[a-z0-9_]+', val or '')
                        if m and m2:
                            restored_map.setdefault(m2.group(0), m.group(1))
                except Exception:
                    pass
    finally:
        con.close()

restored_map.update(KNOWN)
print('total_map', len(restored_map))

async def main():
    api = MarzbanAPI(
        os.getenv('MARZBAN_URL', 'http://127.0.0.1:8000'),
        os.getenv('MARZBAN_USERNAME', 'admin'),
        os.getenv('MARZBAN_PASSWORD', ''),
    )
    assert await api.login()
    await api._load_inbounds()
    users = await api.search_users('falcon_', limit=400)
    changed = same = missing = failed = 0
    for u in users:
        uname = str(u.get('username') or '')
        if not uname.startswith('falcon_'):
            continue
        cur = (((u.get('proxies') or {}).get('vless') or {}).get('id'))
        want = restored_map.get(uname)
        if not want:
            missing += 1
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
            print('restored', uname)
        else:
            failed += 1
            print('FAIL', uname, resp.status_code, resp.text[:160])
    print('summary changed=%s same=%s missing=%s failed=%s' % (changed, same, missing, failed))
    # verify ashkantest + a random
    for target in ('falcon_380721617_ashkantest',):
        data = await api.get_user(target)
        cur = (((data or {}).get('proxies') or {}).get('vless') or {})
        print(target, cur)
        for link in (data or {}).get('links') or [][:1]:
            if ':443' in link:
                print('443', 'vision' if 'vision' in link else 'novision', link[:140])
    await api.close()

asyncio.run(main())
PY
'''


def main() -> None:
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    for i in range(5):
        try:
            c.connect(HOST, username="root", password=PASSWORD, timeout=30, banner_timeout=60, allow_agent=False, look_for_keys=False)
            break
        except Exception as exc:
            print("retry", i, exc)
            time.sleep(3)
    else:
        raise SystemExit("ssh failed")
    stdin, stdout, stderr = c.exec_command(REMOTE, timeout=300)
    print(stdout.read().decode("utf-8", "replace"))
    err = stderr.read().decode("utf-8", "replace")
    if err.strip():
        print("STDERR:", err[-3000:])
    c.close()


if __name__ == "__main__":
    main()
