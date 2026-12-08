#!/usr/bin/env python3
from __future__ import annotations

import io
import tarfile
from pathlib import Path

import paramiko

HOST = "185.202.113.159"
pw_file = Path(r"E:\ashkanmasoumian-backup\_tmp_falcon_pw_ok.txt")
PASSWORD = pw_file.read_text(encoding="utf-8").strip() if pw_file.exists() else "P0ia5pf1dySH^l~x"
ROOT = Path(__file__).resolve().parent
ADMIN_ROOT = ROOT / "falconvpn_admin"
BOT_ROOT = ROOT / "falconvpn_bot"

ADMIN_EXCLUDE_DIRS = {".venv", ".venv_old_broken", ".venv_broken_ashkan", "qa_shots", "__pycache__", "staticfiles", ".git", "media"}
ADMIN_EXCLUDE_FILES = {"qa_panel_playwright.py", "qa_prod_playwright.py", "check_prod_nginx.py", "check_refund_prod.py", "deploy_remote.py", ".env", "db.sqlite3", "qa_server_out.txt", "qa_server_err.txt"}
BOT_EXCLUDE_DIRS = {".venv", "__pycache__", ".git", "data", "tests", "media"}
BOT_EXCLUDE_FILES = {".env", ".bot.lock", "README.md", "migrate_mysql_to_sqlite.py"}


def pack(root: Path, exclude_dirs: set[str], exclude_files: set[str]) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            rel = path.relative_to(root).as_posix()
            if any(p in exclude_dirs for p in Path(rel).parts):
                continue
            if path.name in exclude_files or path.suffix == ".pyc" or path.name.endswith(".sqlite3"):
                continue
            tar.add(path, arcname=rel)
    return buf.getvalue()


REMOTE = r'''
set -e
cp /opt/falcon-admin/.env /tmp/falcon-admin-env.bak
mkdir -p /opt/falcon-admin-backups /root/falcon-bot-backups
tar -czf /opt/falcon-admin-backups/pre_outbound_$(date +%Y%m%d_%H%M%S).tgz -C /opt/falcon-admin panel templates config manage.py || true
tar -xzf /tmp/falcon-admin-update.tgz -C /opt/falcon-admin
cp /tmp/falcon-admin-env.bak /opt/falcon-admin/.env
cd /opt/falcon-admin
/opt/falcon-admin/.venv/bin/python manage.py migrate --noinput
/opt/falcon-admin/.venv/bin/python manage.py collectstatic --noinput >/tmp/cs.out 2>&1 || true
systemctl restart falcon-admin

cp /root/falcon-bot/.env /tmp/falcon-bot-env.bak
tar -czf /root/falcon-bot-backups/pre_outbound_$(date +%Y%m%d_%H%M%S).tgz -C /root/falcon-bot . || true
tar -xzf /tmp/falcon-bot-update.tgz -C /root/falcon-bot
cp /tmp/falcon-bot-env.bak /root/falcon-bot/.env
rm -f /root/falcon-bot/.bot.lock
systemctl restart falcon-bot
sleep 3
systemctl is-active falcon-admin
systemctl is-active falcon-bot
test -f /opt/falcon-admin/panel/outbound.py
grep -n "OutboundMessageBatch\|selected_batch\|create_batch" /opt/falcon-admin/panel/views.py /opt/falcon-admin/panel/models.py | head -20
grep -n "_log_outbound_batch" /root/falcon-bot/handlers/admin.py | head -5
curl -s -o /dev/null -w "login:%{http_code}\n" http://127.0.0.1:8011/falcon/login/
python3 - <<'PY'
import sqlite3
con=sqlite3.connect('/root/data/bot.db')
cur=con.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'panel_outbound%'")
print('tables', cur.fetchall())
con.close()
PY
echo DEPLOY_OK
'''


def main() -> None:
    admin = pack(ADMIN_ROOT, ADMIN_EXCLUDE_DIRS, ADMIN_EXCLUDE_FILES)
    bot = pack(BOT_ROOT, BOT_EXCLUDE_DIRS, BOT_EXCLUDE_FILES)
    print("admin", len(admin), "bot", len(bot))
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username="root", password=PASSWORD, timeout=25, allow_agent=False, look_for_keys=False)
    sftp = c.open_sftp()
    with sftp.file("/tmp/falcon-admin-update.tgz", "wb") as f:
        f.write(admin)
    with sftp.file("/tmp/falcon-bot-update.tgz", "wb") as f:
        f.write(bot)
    with sftp.file("/tmp/deploy_outbound_logs.sh", "w") as f:
        f.write(REMOTE)
    sftp.chmod("/tmp/deploy_outbound_logs.sh", 0o755)
    sftp.close()
    stdin, stdout, stderr = c.exec_command("bash /tmp/deploy_outbound_logs.sh", timeout=300, get_pty=True)
    print(stdout.read().decode("utf-8", "replace"))
    err = stderr.read().decode("utf-8", "replace")
    if err.strip():
        print("STDERR:", err[-2500:])
    c.close()


if __name__ == "__main__":
    main()
