#!/usr/bin/env python3
"""Align Reality dest xver with Apache ProxyProtocol; keep site + VPN working."""
from __future__ import annotations

import sys

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REMOTE = r"""
import json, subprocess, time, urllib.request
from pathlib import Path

cfg_path = Path("/var/lib/marzban/xray_config.json")
cfg = json.loads(cfg_path.read_text())

print("=== reality settings before ===")
for ib in cfg.get("inbounds", []):
    rs = (ib.get("streamSettings") or {}).get("realitySettings") or {}
    if rs:
        print(ib.get("tag"), {k: rs.get(k) for k in (
            "dest", "serverNames", "shortIds", "xver", "show", "fingerprint", "publicKey", "privateKey"
        ) if k in rs or k in ("dest","serverNames","shortIds","xver")})

# Restore apache with ProxyProtocol (Xray Reality uses xver to send it)
ssl_conf = '''<IfModule mod_ssl.c>
<VirtualHost 127.0.0.1:4443>
    RemoteIPProxyProtocol On
    ServerName falconplus.ir
    ServerAlias www.falconplus.ir

    DocumentRoot /var/www/html

    ProxyPreserveHost On
    RequestHeader set X-Forwarded-Proto "https"

    Alias /falcon-static/ /opt/falcon-admin/staticfiles/
    Alias /falcon-media/receipts/ /var/lib/falcon/media/receipts/
    <Directory /opt/falcon-admin/staticfiles>
        Require all granted
    </Directory>
    <Directory /var/lib/falcon/media/receipts>
        Require all granted
    </Directory>
    ProxyPass /falcon-static/ !
    ProxyPass /falcon-media/ !

    ProxyPass /falcon/ http://127.0.0.1:8011/falcon/
    ProxyPassReverse /falcon/ http://127.0.0.1:8011/falcon/

    ProxyPass /s/ http://127.0.0.1:8011/s/
    ProxyPassReverse /s/ http://127.0.0.1:8011/s/

    ProxyPass /dashboard/ http://127.0.0.1:8000/dashboard/
    ProxyPassReverse /dashboard/ http://127.0.0.1:8000/dashboard/
    ProxyPass /api/ http://127.0.0.1:8000/api/
    ProxyPassReverse /api/ http://127.0.0.1:8000/api/
    ProxyPass /sub/ http://127.0.0.1:8012/sub/
    ProxyPassReverse /sub/ http://127.0.0.1:8012/sub/
    ProxyPass /statics/ http://127.0.0.1:8000/statics/
    ProxyPassReverse /statics/ http://127.0.0.1:8000/statics/
    ProxyPass /assets/ http://127.0.0.1:8000/assets/
    ProxyPassReverse /assets/ http://127.0.0.1:8000/assets/

    SSLEngine on
    SSLCertificateFile /etc/letsencrypt/live/falconplus.ir/fullchain.pem
    SSLCertificateKeyFile /etc/letsencrypt/live/falconplus.ir/privkey.pem
    Include /etc/letsencrypt/options-ssl-apache.conf

    ErrorLog ${APACHE_LOG_DIR}/falconplus-ssl-error.log
    CustomLog ${APACHE_LOG_DIR}/falconplus-ssl-access.log combined
</VirtualHost>
</IfModule>
'''
Path("/etc/apache2/sites-enabled/falconplus-ssl.conf").write_text(ssl_conf)
Path("/etc/apache2/sites-available/falconplus-ssl.conf").write_text(ssl_conf)

# Ensure xver=1 on Reality 443 dest so Xray speaks PROXY protocol to Apache
for ib in cfg.get("inbounds", []):
    tag = ib.get("tag")
    rs = (ib.get("streamSettings") or {}).get("realitySettings")
    if not rs:
        continue
    if tag == "VLESS_REALITY_443":
        rs["dest"] = "127.0.0.1:4443"
        rs["xver"] = 1
        rs["serverNames"] = ["falconplus.ir", "www.falconplus.ir"]
        # shortIds: empty first so subscription links (empty sid) work; keep known sids
        rs["shortIds"] = ["", "aabbccddeeff0011", "d6dca68da11bd51e", "1234567890abcdef", "1122334455667788"]
    elif tag == "VLESS_REALITY_2087":
        # external google dest - no xver
        rs["dest"] = "www.google.com:443"
        rs["xver"] = 0
        rs["serverNames"] = ["www.google.com", "google.com", "www.falconplus.ir", "falconplus.ir"]
        rs["shortIds"] = ["", "aabbccddeeff0011", "d6dca68da11bd51e", "1234567890abcdef", "1122334455667788"]

cfg_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False))
Path("/var/lib/marzban/core.json").write_text(cfg_path.read_text())
print("wrote config")

print(subprocess.check_output("apachectl configtest 2>&1", shell=True).decode())
subprocess.check_call(["systemctl", "restart", "apache2"])
time.sleep(2)

# Restart xray via marzban API
def token():
    data = b"username=ashkanamir&password=F%40lC0n%23Adm1n%212026"
    req = urllib.request.Request(
        "http://127.0.0.1:8000/api/admin/token",
        data=data,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    return json.load(urllib.request.urlopen(req, timeout=20))["access_token"]

tok = token()
req = urllib.request.Request(
    "http://127.0.0.1:8000/api/core/restart",
    data=b"{}",
    headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"},
    method="POST",
)
print("core restart", urllib.request.urlopen(req, timeout=60).read().decode())
time.sleep(5)

print("=== reality after ===")
cfg2 = json.loads(cfg_path.read_text())
for ib in cfg2.get("inbounds", []):
    rs = (ib.get("streamSettings") or {}).get("realitySettings") or {}
    if rs:
        print(ib.get("tag"), "dest", rs.get("dest"), "xver", rs.get("xver"), "sni", rs.get("serverNames"), "sid", rs.get("shortIds"))

print("=== probes ===")
# site via public hostname (through xray fallback)
print(subprocess.check_output(
    "curl -skI https://falconplus.ir/ -o /dev/null -w 'site:%{http_code}\\n' --max-time 15 || echo site_fail; "
    "curl -skI https://falconplus.ir/falcon/ -o /dev/null -w 'admin:%{http_code}\\n' --max-time 15 || true; "
    "ss -lntp | grep -E ':(443|2087|4443)\\s' || true",
    shell=True,
).decode())

# Confirm only one xray
print(subprocess.check_output("ps -ef | grep '[x]ray' || true", shell=True).decode())

# Confirm users still injected: use dump
script = "import os,sys; sys.path.insert(0,'/code'); from app.xray.config import XRayConfig; c=XRayConfig(os.environ.get('XRAY_JSON','/var/lib/marzban/xray_config.json')).include_db_users();\n" \
         "print([(i.get('tag'), len((i.get('settings') or {}).get('clients') or [])) for i in c.get('inbounds',[])]);\n" \
         "print('uuid', '777ced7d-1e17-4aea-930f-5c6312f229c6' in c.to_json())"
Path("/tmp/cnt.py").write_text(script)
print(subprocess.check_output(
    "docker cp /tmp/cnt.py marzban-marzban-1:/tmp/cnt.py && docker exec -e PYTHONPATH=/code marzban-marzban-1 python3 /tmp/cnt.py 2>&1",
    shell=True,
).decode())

# Show fixed link for user with empty sid (now accepted)
u = json.load(urllib.request.urlopen(urllib.request.Request(
    "http://127.0.0.1:8000/api/user/falcon_380721617_cloudtigerl",
    headers={"Authorization": "Bearer " + tok},
), timeout=20))
print("LINKS:")
for L in u.get("links") or []:
    print(L)

print("DONE")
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
        with sftp.file("/tmp/fix_reality_dest.py", "w") as f:
            f.write(REMOTE)
        sftp.close()
        stdin, stdout, stderr = c.exec_command("python3 /tmp/fix_reality_dest.py", timeout=120)
        stdout.channel.settimeout(120)
        print(stdout.read().decode("utf-8", "replace"))
        err = stderr.read().decode("utf-8", "replace")
        if err.strip():
            print("---STDERR---")
            print(err[-3000:])
    finally:
        c.close()


if __name__ == "__main__":
    main()
