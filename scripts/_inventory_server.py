#!/usr/bin/env python3
"""Collect full Falcon VPN / Marzban server inventory."""
from __future__ import annotations

import sys

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REMOTE = r"""
import json, sqlite3, subprocess, os, re
from pathlib import Path

def sh(cmd):
    try:
        return subprocess.check_output(cmd, shell=True, stderr=subprocess.STDOUT, text=True, timeout=60)
    except Exception as e:
        return f"ERR: {e}\n"

print("===== HOST =====")
print(sh("hostname; hostname -I; uname -a; cat /etc/os-release | head -8"))
print(sh("nproc; free -h; df -h / /var /opt 2>/dev/null; uptime"))

print("===== NETWORK / DNS =====")
print(sh("ip -br a; echo '---'; ip route | head -10; echo '---'; cat /etc/resolv.conf; echo '---'; dig +short falconplus.ir A 2>/dev/null || host falconplus.ir 2>/dev/null"))

print("===== LISTENING PORTS =====")
print(sh("ss -lntp | grep -E ':(80|443|2087|2088|2096|4443|8000|8011|8012|8443|22)\\s' || ss -lntp | head -40"))

print("===== DOCKER =====")
print(sh("docker ps -a --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}'"))
print(sh("docker compose version 2>/dev/null; ls -la /opt/marzban 2>/dev/null; ls -la /var/lib/marzban 2>/dev/null | head -40"))

print("===== MARZBAN ENV =====")
env = Path("/opt/marzban/.env")
if env.exists():
    for line in env.read_text().splitlines():
        s=line.strip()
        if not s or s.startswith('#'): continue
        # redact secrets
        low=s.lower()
        if any(k in low for k in ('password','secret','token','api_key','private')):
            k=s.split('=',1)[0]
            print(k+"=***REDACTED***")
        else:
            print(s)
else:
    print("NO .env")

print("===== MARZBAN VERSION / XRAY =====")
print(sh("docker exec marzban-marzban-1 cat /code/app/__init__.py 2>/dev/null | head -5; docker exec marzban-marzban-1 python3 -c 'import app; print(getattr(app,\"__version__\", \"?\"))' 2>/dev/null"))
print(sh("/var/lib/marzban/xray-core/xray version 2>/dev/null || docker exec marzban-marzban-1 /var/lib/marzban/xray-core/xray version 2>/dev/null"))

print("===== XRAY CONFIG SUMMARY =====")
cfg=json.loads(Path("/var/lib/marzban/xray_config.json").read_text())
print("log", cfg.get("log"))
print("dns", cfg.get("dns"))
print("outbounds", [o.get("tag") or o.get("protocol") for o in cfg.get("outbounds",[])])
for ib in cfg.get("inbounds",[]):
    ss=ib.get("streamSettings") or {}
    rs=ss.get("realitySettings") or {}
    print("--- INBOUND", ib.get("tag"))
    print("  protocol", ib.get("protocol"), "port", ib.get("port"), "listen", ib.get("listen"))
    print("  network", ss.get("network"), "security", ss.get("security"))
    if rs:
        print("  dest", rs.get("dest"), "xver", rs.get("xver"))
        print("  serverNames", rs.get("serverNames"))
        print("  shortIds", rs.get("shortIds"))
        print("  publicKey", rs.get("publicKey"))
        print("  privateKey", (rs.get("privateKey") or "")[:12]+"...")
    print("  clients_in_file", len(((ib.get("settings") or {}).get("clients") or [])))

print("===== DB STATS =====")
conn=sqlite3.connect("/var/lib/marzban/db.sqlite3")
conn.row_factory=sqlite3.Row
print("users by status:", list(conn.execute("SELECT status, count(*) c FROM users GROUP BY status")))
print("proxy types:", list(conn.execute("SELECT type, count(*) c FROM proxies GROUP BY type")))
print("inbounds:", [dict(r) for r in conn.execute("SELECT * FROM inbounds")])
print("hosts:")
for r in conn.execute("SELECT id,remark,address,port,inbound_tag,sni,fingerprint,is_disabled,security,alpn FROM hosts ORDER BY id"):
    print(" ", dict(r))

print("===== APACHE =====")
print(sh("apache2 -v 2>/dev/null; apachectl -S 2>&1 | head -25"))
print(sh("grep -E 'Listen|4443|80' /etc/apache2/ports.conf"))
print("--- falconplus-ssl.conf head ---")
print("\n".join(Path("/etc/apache2/sites-enabled/falconplus-ssl.conf").read_text().splitlines()[:60]))
print("--- falconplus.conf head ---")
try:
    print("\n".join(Path("/etc/apache2/sites-enabled/falconplus.conf").read_text().splitlines()[:40]))
except Exception as e:
    print(e)

print("===== SYSTEMD / SERVICES =====")
print(sh("systemctl list-units --type=service --state=running | grep -iE 'apache|docker|nginx|marz|falcon|xray|hysteria|bot|uvicorn|gunicorn|caddy' || true"))
print(sh("systemctl list-unit-files | grep -iE 'falcon|marz|xray|bot|sub' || true"))

print("===== FALCON / BOT RELATED =====")
print(sh("ls -la /opt 2>/dev/null; ls -la /opt/falcon* 2>/dev/null; ls -la /var/lib/falcon 2>/dev/null | head -20"))
print(sh("ps -ef | grep -iE 'falcon|uvicorn|gunicorn|python.*(bot|marz|sub)' | grep -v grep | head -30"))
print(sh("ls /etc/systemd/system/*.service 2>/dev/null | xargs -r grep -l -iE 'falcon|bot|sub|marz' 2>/dev/null; for f in /etc/systemd/system/*falcon* /etc/systemd/system/*bot* /etc/systemd/system/*sub*; do [ -f \"$f\" ] && echo ==== $f ==== && cat \"$f\"; done 2>/dev/null"))

print("===== PACKAGES VPN-RELATED =====")
print(sh("dpkg -l | grep -iE 'xray|v2ray|hysteria|nginx|apache|docker|certbot|wireguard|openvpn|sing-box|reality' || true"))
print(sh("which xray v2ray hysteria sing-box nginx apache2 docker certbot 2>/dev/null; ls /var/lib/marzban/xray-core/ 2>/dev/null"))

print("===== SSL CERT =====")
print(sh("ls -la /etc/letsencrypt/live/falconplus.ir/ 2>/dev/null; openssl x509 -in /etc/letsencrypt/live/falconplus.ir/fullchain.pem -noout -subject -dates -issuer 2>/dev/null"))

print("===== FIREWALL =====")
print(sh("ufw status verbose 2>/dev/null || true; iptables -L -n 2>/dev/null | head -40; nft list ruleset 2>/dev/null | head -20 || true"))

print("===== CRON =====")
print(sh("crontab -l 2>/dev/null; ls /etc/cron.d/ 2>/dev/null; grep -R . /etc/cron.d/* 2>/dev/null | head -40"))

print("===== DISK PATHS KEY =====")
print(sh("du -sh /var/lib/marzban /opt/marzban /opt/falcon-admin /var/lib/falcon /var/www/html 2>/dev/null"))

conn.close()
print("===== DONE =====")
"""


def main() -> None:
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(
        "185.202.113.159",
        username="root",
        password="P0ia5pf1dySH^l~x",
        timeout=30,
        look_for_keys=False,
        allow_agent=False,
    )
    try:
        sftp = c.open_sftp()
        with sftp.file("/tmp/inventory_server.py", "w") as f:
            f.write(REMOTE)
        sftp.close()
        stdin, stdout, stderr = c.exec_command("python3 /tmp/inventory_server.py", timeout=180)
        stdout.channel.settimeout(180)
        out = stdout.read().decode("utf-8", "replace")
        print(out)
        err = stderr.read().decode("utf-8", "replace")
        if err.strip():
            print("---STDERR---")
            print(err[-2000:])
        # also save locally
        Path = __import__("pathlib").Path
        out_path = Path(__file__).resolve().parent / "_inventory_output.txt"
        out_path.write_text(out, encoding="utf-8")
        print("SAVED", out_path)
    finally:
        c.close()


if __name__ == "__main__":
    main()
