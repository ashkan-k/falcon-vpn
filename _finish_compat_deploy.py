#!/usr/bin/env python3
from __future__ import annotations

import time
from pathlib import Path

import paramiko

HOST = "185.202.113.159"
pw_file = Path(r"E:\ashkanmasoumian-backup\_tmp_falcon_pw_ok.txt")
PASSWORD = pw_file.read_text(encoding="utf-8").strip() if pw_file.exists() else "P0ia5pf1dySH^l~x"


def connect(retries: int = 5) -> paramiko.SSHClient:
    last = None
    for i in range(retries):
        try:
            c = paramiko.SSHClient()
            c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            c.connect(
                HOST,
                username="root",
                password=PASSWORD,
                timeout=30,
                banner_timeout=60,
                auth_timeout=30,
                allow_agent=False,
                look_for_keys=False,
            )
            return c
        except Exception as exc:
            last = exc
            print(f"connect fail {i+1}: {exc}")
            time.sleep(3 + i * 2)
    raise last  # type: ignore[misc]


def run(c: paramiko.SSHClient, cmd: str, timeout: int = 120) -> str:
    stdin, stdout, stderr = c.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode("utf-8", "replace")
    err = stderr.read().decode("utf-8", "replace")
    if err.strip():
        out += "\nSTDERR:\n" + err[-2500:]
    return out


def main() -> None:
    c = connect()
    print("=== STATUS ===")
    print(run(c, "systemctl is-active falcon-bot; docker ps --format '{{.Names}} {{.Status}}' | head -5; curl -sS -o /dev/null -w 'marzban:%{http_code}\\n' --max-time 8 http://127.0.0.1:8000/dashboard/ || true"))

    print("=== JOURNAL ===")
    print(run(c, "journalctl -u falcon-bot --no-pager -n 60"))

    print("=== CODE CHECK ===")
    print(run(c, """/root/falcon-bot/venv/bin/python - <<'PY'
from marzban_api import SALE_FLOW, SALE_INBOUND_TAGS
from utils.helpers import sanitize_config_name, build_marzban_username, extract_direct_link
print('SALE_FLOW', repr(SALE_FLOW))
print('TAGS', SALE_INBOUND_TAGS)
print('sanitize', sanitize_config_name('ashkan_test13'))
print('username', build_marzban_username(380721617, 'ashkan_test13'))
print('pick', extract_direct_link({'links':[
  'vless://u@h:2087?security=reality&flow=xtls-rprx-vision#a',
  'vless://u@h:443?security=reality&sni=www.cloudflare.com#b',
]}))
PY"""))

    print("=== ENSURE BOT ACTIVE ===")
    print(run(c, "systemctl restart falcon-bot; sleep 4; systemctl is-active falcon-bot || true"))

    print("=== NORMALIZE USERS ===")
    print(run(c, """/root/falcon-bot/venv/bin/python - <<'PY'
import asyncio, os, sys
from dotenv import load_dotenv
load_dotenv('/root/falcon-bot/.env')
sys.path.insert(0, '/root/falcon-bot')
from marzban_api import MarzbanAPI

async def main():
    api = MarzbanAPI(
        os.getenv('MARZBAN_URL', 'http://127.0.0.1:8000'),
        os.getenv('MARZBAN_USERNAME', 'admin'),
        os.getenv('MARZBAN_PASSWORD', ''),
    )
    ok = await api.login()
    print('login', ok)
    if not ok:
        return
    await api._load_inbounds()
    print('inbounds', api.inbounds)
    users = await api.search_users('falcon_', limit=300)
    fixed = skipped = failed = 0
    samples = []
    for u in users:
        uname = str(u.get('username') or '')
        if not uname.startswith('falcon_'):
            continue
        proxies = u.get('proxies') or {}
        vless = proxies.get('vless') or {}
        flow = (vless.get('flow') or '') if isinstance(vless, dict) else ''
        ib = ((u.get('inbounds') or {}).get('vless')) or []
        need = ('vision' in flow.lower()) or ('VLESS_REALITY_2087' not in ib) or ('VLESS_REALITY_443' not in ib)
        if not need:
            skipped += 1
            continue
        res = await api.normalize_sale_proxies(uname)
        if res:
            fixed += 1
            if len(samples) < 8:
                samples.append(uname)
        else:
            failed += 1
            print('FAIL', uname)
    print('normalize_done fixed=%s skipped=%s failed=%s samples=%s' % (fixed, skipped, failed, samples))
    for target in ('falcon_380721617_ashkantest',):
        data = await api.get_user(target)
        if not data:
            print('missing', target)
            continue
        print('user', target, 'flow=', (data.get('proxies') or {}).get('vless'), 'inbounds=', (data.get('inbounds') or {}).get('vless'))
        for link in (data.get('links') or [])[:2]:
            low = link.lower()
            print(' ', '443' if ':443' in low else 'other', 'vision' if 'vision' in low else 'novision', link[:150])
    await api.close()

asyncio.run(main())
PY""", timeout=300))

    print("=== XRAY RESTART IF NEEDED ===")
    print(run(c, """
if [ -f /tmp/falcon_xray_changed ]; then
  echo restarting_marzban
  docker restart marzban
  sleep 6
else
  echo xray_unchanged_or_flag_missing
  # still check sockopt present
  python3 - <<'PY'
import json
from pathlib import Path
p=Path('/var/lib/marzban/xray_config.json')
d=json.loads(p.read_text())
ib=(d.get('inbounds') or [{}])[0]
print('sockopt', (ib.get('streamSettings') or {}).get('sockopt'))
print('dns', d.get('dns'))
PY
fi
curl -sS -o /dev/null -w 'marzban:%{http_code}\\n' --max-time 12 http://127.0.0.1:8000/dashboard/ || true
sysctl -n net.ipv4.tcp_congestion_control net.core.default_qdisc
systemctl is-active falcon-bot
echo FINISH_OK
""", timeout=120))
    c.close()


if __name__ == "__main__":
    main()
