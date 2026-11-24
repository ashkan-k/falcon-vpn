"""Full backup of ashkanmasoumian.com VPS (WordPress + Marzban + Falcon)."""
from __future__ import annotations

import json
import os
import sys
import tarfile
from datetime import datetime, timezone
from pathlib import Path

import paramiko

HOST = "76.13.146.52"
USER = "root"
PASSWORD = os.environ.get("VPS_SSH_PASSWORD", "")
OUT = Path(r"E:\ashkanmasoumian-backup")
REMOTE_TMP = "/tmp/ashkanmasoumian-backup-work"
STAMP = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")


def connect() -> paramiko.SSHClient:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(
        HOST,
        username=USER,
        password=PASSWORD,
        timeout=60,
        banner_timeout=60,
        auth_timeout=60,
        allow_agent=False,
        look_for_keys=False,
    )
    return client


def run(client: paramiko.SSHClient, cmd: str, timeout: int = 600) -> tuple[int, str, str]:
    stdin, stdout, stderr = client.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode("utf-8", errors="replace")
    err = stderr.read().decode("utf-8", errors="replace")
    code = stdout.channel.recv_exit_status()
    return code, out, err


def sftp_get_dir(sftp: paramiko.SFTPClient, remote: str, local: Path) -> None:
    import stat

    local.mkdir(parents=True, exist_ok=True)
    for entry in sftp.listdir_attr(remote):
        rpath = f"{remote}/{entry.filename}"
        lpath = local / entry.filename
        if entry.st_mode and stat.S_ISDIR(entry.st_mode):
            sftp_get_dir(sftp, rpath, lpath)
        else:
            lpath.parent.mkdir(parents=True, exist_ok=True)
            sftp.get(rpath, str(lpath))


PACK_SCRIPT = r'''#!/bin/bash
set +e
WORK="__WORK__"
rm -rf "$WORK"
mkdir -p "$WORK"/{meta,nginx,systemd,cron,ssl,mysql,wordpress,marzban,falcon,docker,misc}

{
  date -u
  hostname
  uname -a
  cat /etc/os-release 2>/dev/null
  ip a
  df -h
  free -h
  docker --version 2>/dev/null
  nginx -v 2>&1
  php -v 2>/dev/null | head -n 2
  mysql --version 2>/dev/null || mariadb --version 2>/dev/null
} > "$WORK/meta/system.txt" 2>&1

ss -tulpn > "$WORK/meta/listeners.txt" 2>&1
systemctl list-units --type=service --all > "$WORK/meta/services.txt" 2>&1
docker ps -a > "$WORK/docker/ps.txt" 2>&1
docker images > "$WORK/docker/images.txt" 2>&1
docker compose ls > "$WORK/docker/compose-ls.txt" 2>&1
docker volume ls > "$WORK/docker/volumes.txt" 2>&1
crontab -l > "$WORK/cron/root.crontab" 2>&1
cp -a /etc/cron.d "$WORK/cron/cron.d" 2>/dev/null

cp -a /etc/nginx "$WORK/nginx/etc-nginx" 2>/dev/null
nginx -T > "$WORK/nginx/nginx-T.conf" 2>&1

if [ -d /etc/letsencrypt ]; then
  tar -C /etc -czf "$WORK/ssl/letsencrypt.tar.gz" letsencrypt
fi

mkdir -p "$WORK/systemd/units"
for u in nginx docker marzban falcon falconvpn falcon-bot falcon-admin gunicorn mysql mariadb; do
  systemctl cat "$u" > "$WORK/systemd/units/${u}.unit" 2>/dev/null
done
find /etc/systemd/system -maxdepth 1 -type f \( -iname '*falcon*' -o -iname '*marz*' -o -iname '*bot*' -o -iname '*gunicorn*' \) -exec cp -a {} "$WORK/systemd/units/" \; 2>/dev/null
ls /etc/systemd/system/*.service 2>/dev/null | head -n 200 > "$WORK/systemd/unit-list.txt"

# WordPress
WP_CONFIG=""
for c in \
  /var/www/html/wp-config.php \
  /var/www/ashkanmasoumian.com/wp-config.php \
  /var/www/ashkanmasoumian/wp-config.php \
  /var/www/www/wp-config.php
do
  if [ -f "$c" ]; then WP_CONFIG="$c"; break; fi
done
if [ -z "$WP_CONFIG" ]; then
  WP_CONFIG=$(find /var/www /home -name wp-config.php 2>/dev/null | head -n 1)
fi

if [ -n "$WP_CONFIG" ] && [ -f "$WP_CONFIG" ]; then
  WP_ROOT=$(dirname "$WP_CONFIG")
  echo "$WP_ROOT" > "$WORK/wordpress/root_path.txt"
  cp -a "$WP_CONFIG" "$WORK/wordpress/wp-config.php"
  python3 - "$WP_CONFIG" "$WORK/wordpress/db.json" <<'PY'
import re, json, sys
text=open(sys.argv[1], encoding='utf-8', errors='replace').read()
def g(name):
    m=re.search(r"define\(\s*['\"]%s['\"]\s*,\s*['\"](.*?)['\"]\s*\)"%name, text)
    return m.group(1) if m else ""
data={k:g(k) for k in ["DB_NAME","DB_USER","DB_PASSWORD","DB_HOST","DB_CHARSET"]}
json.dump(data, open(sys.argv[2],"w"), indent=2)
print(json.dumps(data))
PY
  DB_NAME=$(python3 -c 'import json;print(json.load(open("'"$WORK"'/wordpress/db.json")).get("DB_NAME",""))')
  DB_USER=$(python3 -c 'import json;print(json.load(open("'"$WORK"'/wordpress/db.json")).get("DB_USER",""))')
  DB_PASS=$(python3 -c 'import json;print(json.load(open("'"$WORK"'/wordpress/db.json")).get("DB_PASSWORD",""))')
  DB_HOST=$(python3 -c 'import json;print(json.load(open("'"$WORK"'/wordpress/db.json")).get("DB_HOST") or "localhost")')
  echo "WP dump $DB_NAME@$DB_HOST" > "$WORK/mysql/wordpress.dump.log"
  if command -v mysqldump >/dev/null 2>&1 && [ -n "$DB_NAME" ]; then
    mysqldump -h"${DB_HOST%:*}" -u"$DB_USER" -p"$DB_PASS" --single-transaction --quick --routines --triggers "$DB_NAME" \
      > "$WORK/mysql/wordpress.sql" 2>>"$WORK/mysql/wordpress.dump.log"
    wc -c "$WORK/mysql/wordpress.sql" >> "$WORK/mysql/wordpress.dump.log"
  fi
  tar -C "$(dirname "$WP_ROOT")" \
    --exclude='*/cache/*' --exclude='*/wp-content/cache/*' --exclude='*/node_modules/*' --exclude='*/uploads/cache/*' \
    -czf "$WORK/wordpress/files.tar.gz" "$(basename "$WP_ROOT")" 2>"$WORK/wordpress/tar.err"
  ls -lh "$WORK/wordpress/files.tar.gz" >> "$WORK/wordpress/tar.err" 2>&1
fi

# Marzban paths
: > "$WORK/marzban/paths.txt"
for d in /opt/marzban /var/lib/marzban /opt/Marzban /root/marzban; do
  [ -e "$d" ] && echo "$d" >> "$WORK/marzban/paths.txt"
done
find /opt /root /var/lib /etc -maxdepth 3 \( -iname '*marzban*' -o -iname 'xray*' \) 2>/dev/null | head -n 200 >> "$WORK/marzban/find.txt"
[ -d /opt/marzban ] && tar -C /opt -czf "$WORK/marzban/opt-marzban.tar.gz" marzban
[ -d /var/lib/marzban ] && tar -C /var/lib -czf "$WORK/marzban/var-lib-marzban.tar.gz" marzban
[ -f /opt/marzban/.env ] && cp -a /opt/marzban/.env "$WORK/marzban/opt-marzban.env"
find /opt /root /etc -maxdepth 4 -iname '*.env' 2>/dev/null | head -n 100 > "$WORK/misc/env-files.txt"
while read -r f; do
  [ -f "$f" ] || continue
  case "$f" in
    *marzban*|*falcon*|*bot*)
      safe=$(echo "$f" | tr '/.' '__')
      cp -a "$f" "$WORK/misc/env_${safe}" 2>/dev/null
      ;;
  esac
done < "$WORK/misc/env-files.txt"

# docker volume dumps for marzban-related
for v in $(docker volume ls -q 2>/dev/null | grep -iE 'marz|xray|falcon' || true); do
  docker run --rm -v "$v":/v -v "$WORK/docker":/out alpine:3.20 \
    tar -czf "/out/volume-${v}.tar.gz" -C /v . >/dev/null 2>>"$WORK/docker/volume-dump.log"
done
# also dump compose project dirs
find /opt /root -maxdepth 3 \( -name docker-compose.yml -o -name compose.yml \) 2>/dev/null | head -n 50 > "$WORK/docker/compose-files.txt"
while read -r cf; do
  [ -f "$cf" ] || continue
  dir=$(dirname "$cf")
  base=$(basename "$dir")
  tar -C "$(dirname "$dir")" -czf "$WORK/docker/compose-dir-${base}.tar.gz" "$base" 2>/dev/null
done < "$WORK/docker/compose-files.txt"

# Falcon project trees
: > "$WORK/falcon/paths.txt"
for d in /opt/falcon-vpn /opt/falconvpn /root/falcon-vpn /root/vpn_bot /var/www/falcon /home/falcon /opt/vpn_bot; do
  [ -d "$d" ] && echo "$d" >> "$WORK/falcon/paths.txt"
done
find /opt /root /var/www /home /srv -maxdepth 4 \( -iname 'falconvpn*' -o -iname 'falcon-vpn*' -o -name manage.py -o -name bot.db \) 2>/dev/null | head -n 300 > "$WORK/falcon/find.txt"

python3 - "$WORK/falcon/find.txt" "$WORK/falcon" <<'PY'
from pathlib import Path
import tarfile, sys
find = Path(sys.argv[1])
out = Path(sys.argv[2])
roots = set()
if find.exists():
    for line in find.read_text(errors='replace').splitlines():
        p = Path(line.strip())
        if not p.exists():
            continue
        if p.name == 'manage.py':
            parent = p.parent
            grand = parent.parent
            if (grand / 'falconvpn_admin').exists() or (grand / 'falconvpn_bot').exists():
                roots.add(grand)
            else:
                roots.add(parent)
        elif p.name == 'bot.db':
            # copy db separately
            dest = out / ('db_' + '_'.join(p.parts[-4:]))
            try:
                dest.write_bytes(p.read_bytes())
            except Exception as e:
                (out / (dest.name + '.err')).write_text(str(e))
        elif 'falcon' in p.name.lower() and p.is_dir():
            roots.add(p)
for r in sorted(roots):
    dest = out / f"tree-{r.name}-{abs(hash(str(r)))%10**8}.tar.gz"
    try:
        with tarfile.open(dest, 'w:gz') as tar:
            tar.add(str(r), arcname=r.name)
    except Exception as e:
        (out / (dest.name + '.err')).write_text(str(e))
PY

while read -r p; do
  [ -d "$p" ] || continue
  base=$(basename "$p")
  parent=$(dirname "$p")
  tar -C "$parent" -czf "$WORK/falcon/path-${base}.tar.gz" "$base" 2>/dev/null
done < "$WORK/falcon/paths.txt"

cp -a /etc/mysql "$WORK/mysql/etc-mysql" 2>/dev/null
cp -a /etc/php "$WORK/misc/etc-php" 2>/dev/null
cp -a /etc/hosts "$WORK/misc/hosts" 2>/dev/null
env | sort > "$WORK/misc/root-env.txt" 2>/dev/null
cp -a /etc/passwd "$WORK/misc/passwd" 2>/dev/null
# dump all mysql DBs if root has socket auth
if command -v mysqldump >/dev/null 2>&1; then
  mysqldump --all-databases --single-transaction --quick --routines --triggers \
    > "$WORK/mysql/all-databases.sql" 2>"$WORK/mysql/all-databases.err"
  wc -c "$WORK/mysql/all-databases.sql" >> "$WORK/mysql/all-databases.err" 2>&1
fi

# inventory
find "$WORK" -type f -printf '%s\t%p\n' | sort -n > "$WORK/meta/inventory.txt"
du -sh "$WORK"/* > "$WORK/meta/du.txt" 2>/dev/null

tar -C "$(dirname "$WORK")" -czf "${WORK}.tar.gz" "$(basename "$WORK")"
ls -lh "${WORK}.tar.gz" > "$WORK/../bundle-size.txt"
echo "READY ${WORK}.tar.gz"
'''


def main() -> int:
    if not PASSWORD:
        print("Set VPS_SSH_PASSWORD", file=sys.stderr)
        return 2

    OUT.mkdir(parents=True, exist_ok=True)
    work = OUT / f"snapshot-{STAMP}"
    work.mkdir(parents=True, exist_ok=True)
    print(f"Connecting to {HOST} ...")
    client = connect()
    print("Connected.")

    discover = r"""
set +e
echo '=== uname ==='; uname -a
echo '=== os ==='; cat /etc/os-release
echo '=== disk ==='; df -h
echo '=== docker ps ==='; docker ps -a
echo '=== nginx sites ==='; ls -la /etc/nginx/sites-enabled; ls -la /etc/nginx/conf.d
echo '=== www ==='; ls -la /var/www
echo '=== opt ==='; ls -la /opt
echo '=== find ==='
find /opt /var/www /root /home /var/lib -maxdepth 3 \( -iname '*marzban*' -o -iname '*falcon*' -o -iname 'wp-config.php' -o -iname 'bot.db' -o -iname 'docker-compose.yml' \) 2>/dev/null | head -n 300
echo '=== listeners ==='; ss -tulpn | head -n 120
echo '=== certs ==='; ls -la /etc/letsencrypt/live 2>/dev/null
"""
    code, out, err = run(client, discover, timeout=180)
    (work / "00-discover.txt").write_text(out + "\n\nSTDERR:\n" + err, encoding="utf-8")
    print("Discovery saved. Packing...")

    pack = PACK_SCRIPT.replace("__WORK__", REMOTE_TMP)
    sftp = client.open_sftp()
    remote_sh = "/tmp/ashkan_backup_pack.sh"
    with sftp.file(remote_sh, "w") as f:
        f.write(pack)
    run(client, f"chmod +x {remote_sh}")
    code, out, err = run(client, f"bash {remote_sh}", timeout=2400)
    (work / "01-pack-log.txt").write_text(out + "\n\nSTDERR:\n" + err, encoding="utf-8")
    print(out[-3000:])
    if err:
        print("STDERR tail:", err[-1500:])

    remote_tgz = f"{REMOTE_TMP}.tar.gz"
    local_tgz = work / "server-bundle.tar.gz"
    ok = False
    try:
        size = sftp.stat(remote_tgz).st_size
        print(f"Remote size: {size/1024/1024:.1f} MB — downloading...")
        sftp.get(remote_tgz, str(local_tgz))
        ok = True
    except Exception as exc:
        print(f"tarball download failed: {exc}")
        try:
            print("Falling back to directory download...")
            sftp_get_dir(sftp, REMOTE_TMP, work / "remote-work")
            ok = True
        except Exception as exc2:
            print(f"dir download failed: {exc2}")

    if local_tgz.exists():
        extract_dir = work / "extracted"
        extract_dir.mkdir(exist_ok=True)
        with tarfile.open(local_tgz, "r:gz") as tar:
            tar.extractall(extract_dir)

    run(client, f"rm -rf {REMOTE_TMP} {remote_sh} {remote_tgz}")
    sftp.close()
    client.close()

    manifest = {
        "host": HOST,
        "stamp": STAMP,
        "local_dir": str(work),
        "bundle": str(local_tgz) if local_tgz.exists() else None,
        "ok": ok,
        "created_utc": datetime.now(timezone.utc).isoformat(),
    }
    (work / "MANIFEST.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (OUT / "LATEST.txt").write_text(str(work), encoding="utf-8")
    print("Backup complete:" if ok else "Backup partial:", work)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
