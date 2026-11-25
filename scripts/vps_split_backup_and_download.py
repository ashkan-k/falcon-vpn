"""ساخت آرشیوهای تکه‌تکه روی VPS و دانلود با resume."""
from __future__ import annotations

import os
import time
from pathlib import Path

import paramiko

HOST = "76.13.146.52"
PASSWORD = os.environ.get("VPS_PASSWORD", os.environ.get("FALCON_VPS_PASSWORD", ""))
MYSQL_PWD = "Ashk@n123456789"
OUT = Path(r"E:\ashkanmasoumian-backup\parts")
OUT.mkdir(parents=True, exist_ok=True)

BUILD = rf"""
set -euo pipefail
BK=/tmp/ashkan-parts
rm -rf "$BK"
mkdir -p "$BK"

echo '[1/7] marzban'
tar -C /opt -czf "$BK/01-marzban-opt.tgz" marzban
tar -C /var/lib -czf "$BK/01-marzban-data.tgz" marzban

echo '[2/7] falcon'
tar --exclude='.venv' --exclude='venv' --exclude='*/__pycache__' --exclude='staticfiles' \
  -C /opt -czf "$BK/02-falcon-admin.tgz" falcon-admin
tar --exclude='.venv' --exclude='venv' --exclude='*/__pycache__' \
  -C /root -czf "$BK/02-falcon-bot.tgz" falcon-bot
mkdir -p "$BK/02-falcon-runtime"
cp -a /root/data "$BK/02-falcon-runtime/data" 2>/dev/null || true
cp -a /root/media "$BK/02-falcon-runtime/media" 2>/dev/null || true
cp -a /var/lib/falcon "$BK/02-falcon-runtime/var-lib-falcon" 2>/dev/null || true
cp -a /opt/falcon-admin/.env "$BK/02-falcon-admin.env"
cp -a /root/falcon-bot/.env "$BK/02-falcon-bot.env"
tar -C "$BK/02-falcon-runtime" -czf "$BK/02-falcon-runtime.tgz" .
rm -rf "$BK/02-falcon-runtime"

echo '[3/7] apache ssl systemd scripts'
tar -C /etc -czf "$BK/03-apache2.tgz" apache2
tar -C /etc -czf "$BK/03-letsencrypt.tgz" letsencrypt 2>/dev/null || true
tar -C /root -czf "$BK/03-acme.tgz" .acme.sh 2>/dev/null || true
mkdir -p "$BK/03-systemd"
cp -a /etc/systemd/system/falcon-*.service "$BK/03-systemd/" 2>/dev/null || true
cp -a /etc/systemd/system/backpack-*.service "$BK/03-systemd/" 2>/dev/null || true
cp -a /etc/systemd/system/gost-*.service "$BK/03-systemd/" 2>/dev/null || true
tar -C /etc -czf "$BK/03-backpack.tgz" backpack 2>/dev/null || true
tar -C /etc -czf "$BK/03-gost.tgz" gost 2>/dev/null || true
tar -C /root -czf "$BK/03-root-scripts.tgz" \
  ashkan-deploy.sh create-ashkan-stage.sh create-old-site-docker.sh \
  promote-stage-to-production.sh create-wp-backup.sh apply-reality443.sh install.sh \
  2>/dev/null || true
tar -C "$BK/03-systemd" -czf "$BK/03-systemd.tgz" .
rm -rf "$BK/03-systemd"

echo '[4/7] mysql'
MYSQL_PWD='{MYSQL_PWD}' mysqldump -uroot --all-databases --single-transaction --routines --triggers --events \
  | gzip -c > "$BK/04-all-databases.sql.gz"

echo '[5/7] wordpress live'
tar -C /var/www -czf "$BK/05-wordpress-site.tgz" site
# split large wp archive for reliable download
split -b 200M -d -a 2 "$BK/05-wordpress-site.tgz" "$BK/05-wordpress-site.tgz.part"
rm -f "$BK/05-wordpress-site.tgz"

echo '[6/7] websites docker trees'
tar -C /opt -czf "$BK/06-websites.tgz" websites
split -b 200M -d -a 2 "$BK/06-websites.tgz" "$BK/06-websites.tgz.part"
rm -f "$BK/06-websites.tgz"

echo '[7/7] inventory'
ls -lh "$BK" > "$BK/00-INDEX.txt"
du -sh "$BK"/* >> "$BK/00-INDEX.txt"
echo DONE
"""


def connect():
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(
        HOST,
        username="root",
        password=PASSWORD,
        timeout=40,
        banner_timeout=40,
        auth_timeout=40,
        allow_agent=False,
        look_for_keys=False,
    )
    transport = ssh.get_transport()
    if transport:
        transport.set_keepalive(30)
    return ssh


def download_file(remote: str, local: Path):
    local.parent.mkdir(parents=True, exist_ok=True)
    offset = local.stat().st_size if local.exists() else 0
    while True:
        ssh = connect()
        sftp = ssh.open_sftp()
        try:
            size = sftp.stat(remote).st_size
        except FileNotFoundError:
            sftp.close()
            ssh.close()
            raise
        print(f"↓ {remote} ({offset}/{size})", flush=True)
        try:
            with sftp.file(remote, "rb") as rf, open(local, "ab" if offset else "wb") as lf:
                rf.seek(offset)
                while offset < size:
                    n = min(2 * 1024 * 1024, size - offset)
                    chunk = rf.read(n)
                    if not chunk:
                        time.sleep(0.2)
                        continue
                    lf.write(chunk)
                    offset += len(chunk)
            sftp.close()
            ssh.close()
            if offset >= size:
                print(f"  OK {local.name} {offset}", flush=True)
                return
        except Exception as exc:
            print(f"  retry @{offset}: {exc}", flush=True)
            try:
                sftp.close()
                ssh.close()
            except Exception:
                pass
            time.sleep(4)


def main():
    print("Building split archives on VPS…", flush=True)
    ssh = connect()
    sftp = ssh.open_sftp()
    with sftp.file("/tmp/build_parts.sh", "w") as f:
        f.write(BUILD)
    sftp.close()
    _i, o, e = ssh.exec_command("bash /tmp/build_parts.sh", timeout=7200)
    # stream
    while True:
        line = o.readline()
        if not line:
            break
        print(line.rstrip(), flush=True)
    err = e.read().decode("utf-8", "replace")
    code = o.channel.recv_exit_status()
    if err.strip():
        print("STDERR:", err[-2500:], flush=True)
    ssh.close()
    if code != 0:
        raise SystemExit(f"build failed: {code}")

    ssh = connect()
    sftp = ssh.open_sftp()
    names = sorted(sftp.listdir("/tmp/ashkan-parts"))
    sftp.close()
    ssh.close()
    print("Files:", names, flush=True)

    for name in names:
        download_file(f"/tmp/ashkan-parts/{name}", OUT / name)

    Path(r"E:\ashkanmasoumian-backup\LATEST.txt").write_text(str(OUT), encoding="utf-8")
    print("ALL PARTS DOWNLOADED to", OUT, flush=True)


if __name__ == "__main__":
    main()
