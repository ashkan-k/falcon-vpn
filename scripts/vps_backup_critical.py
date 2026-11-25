"""بکاپ تکمیلی بخش‌هایی که tar قبلی به‌خاطر exclude خراب شده بود + apache/gost/backpack."""
from __future__ import annotations

import os
import time
from pathlib import Path

import paramiko

HOST = "76.13.146.52"
PASSWORD = os.environ.get("VPS_PASSWORD", os.environ.get("FALCON_VPS_PASSWORD", ""))
OUT = Path(r"E:\ashkanmasoumian-backup\critical_extra")
OUT.mkdir(parents=True, exist_ok=True)

SCRIPT = r"""
set -euo pipefail
ST=/tmp/ashkan-critical
OUT=/tmp/ashkan-critical.tgz
rm -rf "$ST" "$OUT"
mkdir -p "$ST"

# exclude BEFORE -C/-czf operands
tar --exclude='.venv' --exclude='venv' --exclude='*/__pycache__' --exclude='staticfiles' \
  -C /opt -czf "$ST/falcon-admin.tgz" falcon-admin
tar --exclude='.venv' --exclude='venv' --exclude='*/__pycache__' \
  -C /root -czf "$ST/falcon-bot.tgz" falcon-bot
tar -C /var/www -czf "$ST/wordpress-site.tgz" site
tar -C /opt -czf "$ST/websites.tgz" websites
tar -C /var/lib -czf "$ST/marzban-data.tgz" marzban
tar -C /opt -czf "$ST/marzban-opt.tgz" marzban
tar -C /etc -czf "$ST/apache2.tgz" apache2
tar -C /etc -czf "$ST/letsencrypt.tgz" letsencrypt 2>/dev/null || true
tar -C /root -czf "$ST/acme.tgz" .acme.sh 2>/dev/null || true
tar -C /etc -czf "$ST/backpack.tgz" backpack 2>/dev/null || true
tar -C /etc -czf "$ST/gost.tgz" gost 2>/dev/null || true
mkdir -p "$ST/systemd"
cp -a /etc/systemd/system/falcon-*.service "$ST/systemd/" 2>/dev/null || true
cp -a /etc/systemd/system/backpack-*.service "$ST/systemd/" 2>/dev/null || true
cp -a /etc/systemd/system/gost-*.service "$ST/systemd/" 2>/dev/null || true
cp -a /root/data "$ST/root-data" 2>/dev/null || true
cp -a /root/media "$ST/root-media" 2>/dev/null || true
mkdir -p "$ST/falcon-media"
cp -a /var/lib/falcon "$ST/falcon-media/var-lib-falcon" 2>/dev/null || true
mysqldump --all-databases --single-transaction --routines --triggers --events > "$ST/all-databases.sql" || true
cp -a /opt/falcon-admin/.env "$ST/falcon-admin.env" 2>/dev/null || true
cp -a /root/falcon-bot/.env "$ST/falcon-bot.env" 2>/dev/null || true
cp -a /opt/marzban/.env "$ST/marzban.env" 2>/dev/null || true
cp -a /opt/marzban/docker-compose.yml "$ST/marzban-compose.yml" 2>/dev/null || true

tar -C "$ST" -czf "$OUT" .
ls -lh "$OUT"
echo DONE:$OUT
"""


def connect():
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(HOST, username="root", password=PASSWORD, timeout=40, allow_agent=False, look_for_keys=False)
    return ssh


def download_with_resume(remote: str, local: Path):
    offset = local.stat().st_size if local.exists() else 0
    while True:
        ssh = connect()
        sftp = ssh.open_sftp()
        size = sftp.stat(remote).st_size
        print(f"download {remote} size={size} offset={offset}", flush=True)
        try:
            with sftp.file(remote, "rb") as rf, open(local, "ab" if offset else "wb") as lf:
                rf.seek(offset)
                while offset < size:
                    chunk = rf.read(min(4 * 1024 * 1024, size - offset))
                    if not chunk:
                        break
                    lf.write(chunk)
                    offset += len(chunk)
                    if offset % (40 * 1024 * 1024) < 4 * 1024 * 1024:
                        print(f"  {offset}/{size}", flush=True)
            sftp.close()
            ssh.close()
            if offset >= size:
                return
        except Exception as exc:
            print("retry", exc, flush=True)
            try:
                sftp.close()
                ssh.close()
            except Exception:
                pass
            time.sleep(3)


def main():
    ssh = connect()
    sftp = ssh.open_sftp()
    with sftp.file("/tmp/do_critical.sh", "w") as f:
        f.write(SCRIPT)
    print("building critical archive…", flush=True)
    _i, o, e = ssh.exec_command("bash /tmp/do_critical.sh", timeout=7200)
    print(o.read().decode("utf-8", "replace"), flush=True)
    err = e.read().decode("utf-8", "replace")
    if err.strip():
        print("STDERR", err[-2000:], flush=True)
    sftp.close()
    ssh.close()
    local = OUT / "ashkan-critical.tgz"
    download_with_resume("/tmp/ashkan-critical.tgz", local)
    print("OK", local, local.stat().st_size, flush=True)


if __name__ == "__main__":
    main()
