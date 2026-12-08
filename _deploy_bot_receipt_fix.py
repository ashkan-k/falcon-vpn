#!/usr/bin/env python3
"""Deploy bot receipt/IPv4 fixes to Falcon VPS and prefer IPv4 for Telegram."""
from __future__ import annotations

import io
import tarfile
from pathlib import Path

import paramiko

HOST = "185.202.113.159"
pw_file = Path(r"E:\ashkanmasoumian-backup\_tmp_falcon_pw_ok.txt")
PASSWORD = pw_file.read_text(encoding="utf-8").strip() if pw_file.exists() else "P0ia5pf1dySH^l~x"
BOT_ROOT = Path(__file__).resolve().parent / "falconvpn_bot"

EXCLUDE_DIRS = {".venv", "__pycache__", ".git", "data", "tests", "media"}
EXCLUDE_FILES = {".env", ".bot.lock", "README.md", "migrate_mysql_to_sqlite.py"}


def pack_bot() -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for path in BOT_ROOT.rglob("*"):
            if not path.is_file():
                continue
            rel = path.relative_to(BOT_ROOT).as_posix()
            parts = Path(rel).parts
            if any(p in EXCLUDE_DIRS for p in parts):
                continue
            if path.name in EXCLUDE_FILES or path.suffix == ".pyc":
                continue
            tar.add(path, arcname=rel)
    return buf.getvalue()


REMOTE = r'''
set -e
# Prefer IPv4 over broken IPv6 for Telegram API
if ! grep -q 'precedence :ffff:0:0/96' /etc/gai.conf 2>/dev/null; then
  echo 'precedence :ffff:0:0/96  100' >> /etc/gai.conf
  echo 'gai.conf updated for IPv4 preference'
else
  echo 'gai.conf already prefers IPv4'
fi

mkdir -p /root/falcon-bot /root/falcon-bot-backups /var/lib/falcon/media/receipts
tar -czf /root/falcon-bot-backups/pre_receipt_$(date +%Y%m%d_%H%M%S).tgz -C /root/falcon-bot . || true
cp /root/falcon-bot/.env /tmp/falcon-bot-env.bak 2>/dev/null || true
tar -xzf /tmp/falcon-bot-update.tgz -C /root/falcon-bot
if [ -f /tmp/falcon-bot-env.bak ]; then
  cp /tmp/falcon-bot-env.bak /root/falcon-bot/.env
fi
grep -q 'DB_PATH=' /root/falcon-bot/.env || echo 'DB_PATH=/root/data/bot.db' >> /root/falcon-bot/.env
sed -i 's|^DB_PATH=.*|DB_PATH=/root/data/bot.db|' /root/falcon-bot/.env || true
chmod 775 /var/lib/falcon/media/receipts || true
rm -f /root/falcon-bot/.bot.lock
systemctl restart falcon-bot
sleep 3
systemctl is-active falcon-bot
grep -n "HTTPXRequest\|دانلود رسید سفارش\|tg:" /root/falcon-bot/main.py /root/falcon-bot/handlers/shop.py | head -20
journalctl -u falcon-bot --no-pager -n 25
# quick connectivity after gai change
curl -sS -o /dev/null -w 'tg:%{http_code}\n' --max-time 15 https://api.telegram.org/ || true
getent ahosts api.telegram.org | head -3
echo DEPLOY_OK
'''


def main() -> None:
    data = pack_bot()
    print("bot_archive_bytes", len(data))
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username="root", password=PASSWORD, timeout=25, allow_agent=False, look_for_keys=False)
    sftp = c.open_sftp()
    with sftp.file("/tmp/falcon-bot-update.tgz", "wb") as fh:
        fh.write(data)
    with sftp.file("/tmp/deploy_bot_receipt_fix.sh", "w") as fh:
        fh.write(REMOTE)
    sftp.chmod("/tmp/deploy_bot_receipt_fix.sh", 0o755)
    sftp.close()
    stdin, stdout, stderr = c.exec_command("bash /tmp/deploy_bot_receipt_fix.sh", timeout=180, get_pty=True)
    print(stdout.read().decode("utf-8", "replace"))
    err = stderr.read().decode("utf-8", "replace")
    if err.strip():
        print("STDERR:", err[-2000:])
    c.close()


if __name__ == "__main__":
    main()
