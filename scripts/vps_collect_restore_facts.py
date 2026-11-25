"""جمع‌آوری جزئیات نصب برای پرامپت بازگردانی — خروجی در E:\\ashkanmasoumian-backup\\RESTORE_FACTS"""
from __future__ import annotations

import os

from pathlib import Path

import paramiko

HOST = "76.13.146.52"
PASSWORD = os.environ.get("FALCON_VPS_PASSWORD", "")
OUT = Path(r"E:\ashkanmasoumian-backup\RESTORE_FACTS")
OUT.mkdir(parents=True, exist_ok=True)

CMDS = {
    "falcon-admin.service": "systemctl cat falcon-admin.service",
    "falcon-bot.service": "systemctl cat falcon-bot.service",
    "nginx-T": "nginx -T 2>&1 | head -c 400000",
    "marzban-compose": "cat /opt/marzban/docker-compose.yml",
    "marzban-env-redacted": "sed -E 's/(PASSWORD|SECRET|TOKEN|KEY)=.*/\\1=***REDACTED***/I' /opt/marzban/.env",
    "marzban-env-full": "cat /opt/marzban/.env",
    "falcon-admin-tree": "ls -la /opt/falcon-admin; find /opt/falcon-admin -maxdepth 2 -type f -name '*.env' -o -name 'gunicorn*' -o -name '*.service' 2>/dev/null | head -50",
    "falcon-admin-env": "find /opt/falcon-admin -maxdepth 3 -name '.env' | while read f; do echo ===== $f; cat \"$f\"; done",
    "falcon-bot-env": "find /root/falcon-bot -maxdepth 3 -name '.env' | while read f; do echo ===== $f; cat \"$f\"; done",
    "falcon-bot-tree": "ls -la /root/falcon-bot; ls -la /root/data /root/media /opt/media 2>/dev/null",
    "wp-config-live": "grep -E \"DB_|table_prefix|AUTH_|SECURE_|LOGGED|NONCE|DOMAIN|WP_\" /var/www/site/wp-config.php | head -80",
    "mysql-dbs": "mysql -N -e 'SHOW DATABASES'",
    "listening": "ss -tlnp",
    "docker-ps": "docker ps -a",
    "websites-tree": "find /opt/websites -maxdepth 3 -type f \\( -name docker-compose.yml -o -name .env -o -name wp-config.php \\) 2>/dev/null",
    "php-version": "php -v | head -2; mysql --version; nginx -v 2>&1; docker --version",
    "ufw": "ufw status verbose 2>/dev/null || iptables -S | head -80",
    "ssl-certs": "ls -la /root/.acme.sh 2>/dev/null; ls -la /var/lib/marzban/certs 2>/dev/null; ls /etc/letsencrypt/live 2>/dev/null",
}

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(HOST, username="root", password=PASSWORD, timeout=30, allow_agent=False, look_for_keys=False)

index = []
for name, cmd in CMDS.items():
    print("collect", name, flush=True)
    _i, out, err = ssh.exec_command(cmd, timeout=180)
    text = out.read().decode("utf-8", "replace")
    e = err.read().decode("utf-8", "replace")
    path = OUT / f"{name}.txt"
    path.write_text(text + ("\n\nSTDERR:\n" + e if e.strip() else ""), encoding="utf-8")
    index.append(name)

(OUT / "INDEX.txt").write_text("\n".join(index), encoding="utf-8")
ssh.close()
print("Wrote", OUT)
