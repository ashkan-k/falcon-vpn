#!/usr/bin/env python3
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
            if any(p in EXCLUDE_DIRS for p in Path(rel).parts):
                continue
            if path.name in EXCLUDE_FILES or path.suffix == ".pyc":
                continue
            tar.add(path, arcname=rel)
    return buf.getvalue()


REMOTE = r'''
set -e
mkdir -p /root/falcon-bot-backups
tar -czf /root/falcon-bot-backups/pre_name_$(date +%Y%m%d_%H%M%S).tgz -C /root/falcon-bot . || true
cp /root/falcon-bot/.env /tmp/falcon-bot-env.bak
tar -xzf /tmp/falcon-bot-update.tgz -C /root/falcon-bot
cp /tmp/falcon-bot-env.bak /root/falcon-bot/.env
rm -f /root/falcon-bot/.bot.lock
systemctl restart falcon-bot
sleep 2
systemctl is-active falcon-bot
grep -n "a-z0-9_\|عدد و _\|ashkan_01" /root/falcon-bot/utils/helpers.py /root/falcon-bot/handlers/buy.py | head -20
/root/falcon-bot/venv/bin/python - <<'PY'
from utils.helpers import sanitize_config_name as s
cases = ["ashkan", "ashkan_01", "ali123", "علی", "ali-reza", "__", "trialx"]
for c in cases:
    print(c, "=>", s(c))
PY
echo DEPLOY_OK
'''


def main() -> None:
    data = pack_bot()
    print("bytes", len(data))
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username="root", password=PASSWORD, timeout=25, allow_agent=False, look_for_keys=False)
    sftp = c.open_sftp()
    with sftp.file("/tmp/falcon-bot-update.tgz", "wb") as f:
        f.write(data)
    with sftp.file("/tmp/deploy_bot_name_rules.sh", "w") as f:
        f.write(REMOTE)
    sftp.chmod("/tmp/deploy_bot_name_rules.sh", 0o755)
    sftp.close()
    stdin, stdout, stderr = c.exec_command("bash /tmp/deploy_bot_name_rules.sh", timeout=120, get_pty=True)
    print(stdout.read().decode("utf-8", "replace"))
    err = stderr.read().decode("utf-8", "replace")
    if err.strip():
        print("STDERR:", err[-1500:])
    c.close()


if __name__ == "__main__":
    main()
