"""Upload Falcon admin panel + Telegram bot to production and restart services.

Does not overwrite production .env files.
"""
from __future__ import annotations

import os

import io
import sys
import tarfile
from pathlib import Path

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent
BOT_ROOT = ROOT.parent / "falconvpn_bot"
HOST = "76.13.146.52"
PASSWORD = os.getenv("FALCON_VPS_PASSWORD", "")
if not PASSWORD:
    raise SystemExit("set FALCON_VPS_PASSWORD before running this script")

ADMIN_EXCLUDE_DIRS = {
    ".venv",
    ".venv_old_broken",
    ".venv_broken_ashkan",
    "qa_shots",
    "__pycache__",
    "staticfiles",
    ".git",
    "media",
}
ADMIN_EXCLUDE_FILES = {
    "qa_panel_playwright.py",
    "qa_prod_playwright.py",
    "check_prod_nginx.py",
    "check_refund_prod.py",
    "deploy_remote.py",
    ".env",
    "db.sqlite3",
    "qa_server_out.txt",
    "qa_server_err.txt",
}
BOT_EXCLUDE_DIRS = {
    ".venv",
    "__pycache__",
    ".git",
    "data",
    "tests",
}
BOT_EXCLUDE_FILES = {
    ".env",
    ".bot.lock",
    "README.md",
    "migrate_mysql_to_sqlite.py",
}


def _pack(root: Path, exclude_dirs: set[str], exclude_files: set[str]) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            rel = path.relative_to(root).as_posix()
            parts = Path(rel).parts
            if any(p in exclude_dirs for p in parts):
                continue
            if path.name in exclude_files or path.suffix == ".pyc":
                continue
            if path.name.endswith(".sqlite3"):
                continue
            tar.add(path, arcname=rel)
    return buf.getvalue()


def build_admin_archive() -> bytes:
    return _pack(ROOT, ADMIN_EXCLUDE_DIRS, ADMIN_EXCLUDE_FILES)


def build_bot_archive() -> bytes:
    return _pack(BOT_ROOT, BOT_EXCLUDE_DIRS, BOT_EXCLUDE_FILES)


REMOTE_ADMIN = r"""
set -e
cp /opt/falcon-admin/.env /tmp/falcon-admin-env.bak 2>/dev/null || true
cd /opt/falcon-admin
mkdir -p /opt/falcon-admin-backups
tar -czf /opt/falcon-admin-backups/pre_$(date +%Y%m%d_%H%M%S).tgz panel templates static config manage.py requirements.txt || true
tar -xzf /tmp/falcon-admin-update.tgz -C /opt/falcon-admin
if [ -f /tmp/falcon-admin-env.bak ]; then
  cp /tmp/falcon-admin-env.bak /opt/falcon-admin/.env
fi
grep -q 'DB_PATH=' /opt/falcon-admin/.env || echo 'DB_PATH=/root/data/bot.db' >> /opt/falcon-admin/.env
sed -i 's|^DB_PATH=.*|DB_PATH=/root/data/bot.db|' /opt/falcon-admin/.env || true
chown -R www-data:www-data /opt/falcon-admin/panel /opt/falcon-admin/templates /opt/falcon-admin/static /opt/falcon-admin/config 2>/dev/null || true
cd /opt/falcon-admin
/opt/falcon-admin/.venv/bin/python manage.py migrate --noinput
/opt/falcon-admin/.venv/bin/python manage.py collectstatic --noinput
systemctl restart falcon-admin
sleep 2
systemctl is-active falcon-admin
curl -s -o /dev/null -w "login:%{http_code}\n" http://127.0.0.1:8011/falcon/login/ || true
test -f /opt/falcon-admin/panel/wordpress_sync.py
test -f /opt/falcon-admin/panel/wordpress_views.py
grep -n "api/wp/plans" /opt/falcon-admin/panel/urls.py | head -1
grep -n "هشدار مصرف حجم" /opt/falcon-admin/panel/management/commands/falcon_watch.py | head -1
echo DEPLOY_OK
"""

REMOTE_BOT = r"""
set -e
mkdir -p /root/falcon-bot /root/falcon-bot-backups
if [ -d /root/falcon-bot ]; then
  tar -czf /root/falcon-bot-backups/pre_$(date +%Y%m%d_%H%M%S).tgz -C /root/falcon-bot . || true
fi
cp /root/falcon-bot/.env /tmp/falcon-bot-env.bak 2>/dev/null || true
tar -xzf /tmp/falcon-bot-update.tgz -C /root/falcon-bot
if [ -f /tmp/falcon-bot-env.bak ]; then
  cp /tmp/falcon-bot-env.bak /root/falcon-bot/.env
fi
# keep bot on the shared live DB
if [ -f /root/falcon-bot/.env ]; then
  grep -q 'DB_PATH=' /root/falcon-bot/.env || echo 'DB_PATH=/root/data/bot.db' >> /root/falcon-bot/.env
  sed -i 's|^DB_PATH=.*|DB_PATH=/root/data/bot.db|' /root/falcon-bot/.env || true
fi
rm -f /root/falcon-bot/.bot.lock
systemctl restart falcon-bot 2>/dev/null || systemctl restart falconvpn-bot 2>/dev/null || true
sleep 2
systemctl is-active falcon-bot 2>/dev/null || systemctl is-active falconvpn-bot 2>/dev/null || echo bot-service-unknown
grep -n "awaiting_receipt_keyboard\|شماره پیگیری سفارش\|تمدید همان کانفیگ" /root/falcon-bot/handlers/shop.py /root/falcon-bot/utils/keyboard.py /root/falcon-bot/utils/helpers.py | head -8
grep -n "HELP_PARTS\|آموزش اتصال" /root/falcon-bot/handlers/support.py | head -3
echo BOT_OK
"""


def main() -> None:
    admin_data = build_admin_archive()
    bot_data = build_bot_archive()
    print("admin_archive_bytes", len(admin_data))
    print("bot_archive_bytes", len(bot_data))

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
    sftp = client.open_sftp()
    with sftp.file("/tmp/falcon-admin-update.tgz", "wb") as fh:
        fh.write(admin_data)
    with sftp.file("/tmp/falcon-bot-update.tgz", "wb") as fh:
        fh.write(bot_data)
    sftp.close()

    stdin, stdout, stderr = client.exec_command(REMOTE_ADMIN, timeout=240)
    out = stdout.read().decode("utf-8", "replace")
    err = stderr.read().decode("utf-8", "replace")
    print(out)
    if err.strip():
        print("ADMIN_STDERR:", err[-2500:])
    if "DEPLOY_OK" not in out:
        client.close()
        raise SystemExit(1)

    stdin, stdout, stderr = client.exec_command(REMOTE_BOT, timeout=180)
    bout = stdout.read().decode("utf-8", "replace")
    berr = stderr.read().decode("utf-8", "replace")
    print(bout)
    if berr.strip():
        print("BOT_STDERR:", berr[-1500:])
    client.close()
    if "BOT_OK" not in bout:
        raise SystemExit(1)
    print("DEPLOY_DONE")


if __name__ == "__main__":
    main()
