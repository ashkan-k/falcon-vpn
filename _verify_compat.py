#!/usr/bin/env python3
from __future__ import annotations

import time
from pathlib import Path

import paramiko

HOST = "185.202.113.159"
pw_file = Path(r"E:\ashkanmasoumian-backup\_tmp_falcon_pw_ok.txt")
PASSWORD = pw_file.read_text(encoding="utf-8").strip() if pw_file.exists() else "P0ia5pf1dySH^l~x"

CMD = r"""
systemctl is-active falcon-bot
sysctl -n net.ipv4.tcp_congestion_control net.core.default_qdisc
curl -sS -o /dev/null -w 'marzban:%{http_code}\n' --max-time 8 http://127.0.0.1:8000/dashboard/ || true
cd /root/falcon-bot && ./venv/bin/python - <<'PY'
from marzban_api import SALE_FLOW, SALE_INBOUND_TAGS
from utils.helpers import sanitize_config_name, build_marzban_username, extract_direct_link
print('flow', repr(SALE_FLOW))
print('tags', SALE_INBOUND_TAGS)
print('name', sanitize_config_name('ashkan_test13'), build_marzban_username(380721617, 'ashkan_test13'))
links = [
    'vless://u@h:443?security=reality&flow=xtls-rprx-vision#v',
    'vless://u@h:443?security=reality&sni=www.cloudflare.com#ok',
]
print('pick', extract_direct_link({'links': links}))
PY
journalctl -u falcon-bot --no-pager -n 6
"""


def main() -> None:
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    for i in range(6):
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
            break
        except Exception as exc:
            print("retry", i, exc)
            time.sleep(3)
    else:
        raise SystemExit("ssh failed")
    stdin, stdout, stderr = c.exec_command(CMD, timeout=60)
    print(stdout.read().decode("utf-8", "replace"))
    err = stderr.read().decode("utf-8", "replace")
    if err.strip():
        print("STDERR:", err[-800:])
    c.close()


if __name__ == "__main__":
    main()
