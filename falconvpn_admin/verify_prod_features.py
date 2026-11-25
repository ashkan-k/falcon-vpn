"""Verify deployed features on production."""
from __future__ import annotations

import os

import sys

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HOST = "76.13.146.52"
PASSWORD = os.environ.get("FALCON_VPS_PASSWORD", "")


def main() -> None:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(
        HOST,
        username="root",
        password=PASSWORD,
        timeout=25,
        look_for_keys=False,
        allow_agent=False,
    )
    cmds = [
        "systemctl is-active falcon-bot; systemctl is-active falcon-admin",
        "sqlite3 /root/data/bot.db \"SELECT key, length(value) FROM bot_settings WHERE key IN ('help_message','support_text');\"",
        "grep -n \"def start_renew\\|renew_username\\|BTN_CANCEL =\" /root/falcon-bot/handlers/shop.py /root/falcon-bot/utils/keyboard.py /root/falcon-bot/handlers/commerce.py | head -20",
        "grep -n \"ltr_mark\\|DEFAULT_HELP\" /root/falcon-bot/utils/helpers.py /root/falcon-bot/handlers/support.py | head -15",
        "grep -n \"تسویه همکاری\\|همه\" /opt/falcon-admin/templates/panel/accounting.html | head -15",
        "grep -n \"شماره سفارش\\|تاریخ ثبت (شمسی)\" /opt/falcon-admin/panel/views.py | head -10",
        "grep -n \"def renew_user\" /root/falcon-bot/marzban_api.py /opt/falcon-admin/panel/marzban.py",
        "journalctl -u falcon-bot -n 15 --no-pager",
        "sqlite3 /root/data/bot.db \"PRAGMA table_info(orders);\" | grep -E 'renew|config_name'",
    ]
    for cmd in cmds:
        print("====", cmd[:90])
        _stdin, stdout, stderr = client.exec_command(cmd, timeout=40)
        out = stdout.read().decode("utf-8", "replace")
        err = stderr.read().decode("utf-8", "replace")
        print(out)
        if err.strip():
            print("ERR:", err[-800:])
    client.close()


if __name__ == "__main__":
    main()
