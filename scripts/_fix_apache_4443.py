#!/usr/bin/env python3
"""Repair Apache TLS on 127.0.0.1:4443 used as Reality dest."""
from __future__ import annotations

import sys

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REMOTE = r"""
import subprocess, time, os
from pathlib import Path

print("=== ssl conf ===")
print(Path("/etc/apache2/sites-enabled/falconplus-ssl.conf").read_text())
print("=== ports.conf ===")
print(Path("/etc/apache2/ports.conf").read_text())

print("=== cert files ===")
print(subprocess.check_output(
    "ls -la /etc/letsencrypt/live/falconplus.ir/ 2>/dev/null || true; "
    "ls -la /etc/ssl/falconplus* 2>/dev/null || true; "
    "ls -la /etc/apache2/ssl/ 2>/dev/null || true; "
    "grep -R SSLCertificate /etc/apache2/sites-enabled/ 2>/dev/null",
    shell=True,
).decode())

print("=== apache error log ===")
print(subprocess.check_output("tail -40 /var/log/apache2/error.log 2>/dev/null || true", shell=True).decode())

print("=== apachectl configtest ===")
print(subprocess.check_output("apachectl configtest 2>&1 || true", shell=True).decode())

# Find any valid cert
cands = subprocess.check_output(
    "find /etc/letsencrypt/live /etc/ssl /var/lib/marzban -name 'fullchain*.pem' -o -name 'cert.pem' 2>/dev/null | head -20",
    shell=True,
).decode()
print("cert candidates", cands)

# If letsencrypt exists, ensure conf points to it and restart apache
live = Path("/etc/letsencrypt/live/falconplus.ir")
if (live / "fullchain.pem").exists() and (live / "privkey.pem").exists():
    conf = Path("/etc/apache2/sites-enabled/falconplus-ssl.conf")
    text = conf.read_text()
    print("current conf ok? fullchain in conf", "fullchain" in text)
    # rewrite a clean working vhost if needed
    new = '''<IfModule mod_ssl.c>
<VirtualHost 127.0.0.1:4443>
    ServerName falconplus.ir
    ServerAlias www.falconplus.ir
    DocumentRoot /var/www/html

    SSLEngine on
    SSLCertificateFile /etc/letsencrypt/live/falconplus.ir/fullchain.pem
    SSLCertificateKeyFile /etc/letsencrypt/live/falconplus.ir/privkey.pem

    <Directory /var/www/html>
        Options FollowSymLinks
        AllowOverride All
        Require all granted
    </Directory>

    ErrorLog ${APACHE_LOG_DIR}/falconplus_ssl_error.log
    CustomLog ${APACHE_LOG_DIR}/falconplus_ssl_access.log combined
</VirtualHost>
</IfModule>
'''
    conf.write_text(new)
    # also update sites-available
    Path("/etc/apache2/sites-available/falconplus-ssl.conf").write_text(new)
    subprocess.check_call(["a2enmod", "ssl"])
    print(subprocess.check_output("apachectl configtest 2>&1", shell=True).decode())
    subprocess.check_call(["systemctl", "restart", "apache2"])
    time.sleep(2)
    print("=== probe after fix ===")
    print(subprocess.check_output(
        "curl -skI https://127.0.0.1:4443/ -H 'Host: falconplus.ir' -o /dev/null -w 'https4443:%{http_code}\\n' --max-time 5; "
        "echo | openssl s_client -connect 127.0.0.1:4443 -servername falconplus.ir 2>/dev/null | openssl x509 -noout -subject -dates 2>/dev/null || true",
        shell=True,
    ).decode())
else:
    print("NO LETSENCRYPT CERT - checking self-signed fallback")
    # create self-signed so Reality dest at least speaks TLS
    Path("/etc/apache2/ssl").mkdir(parents=True, exist_ok=True)
    if not Path("/etc/apache2/ssl/falconplus.crt").exists():
        subprocess.check_call(
            "openssl req -x509 -nodes -newkey rsa:2048 -days 365 "
            "-keyout /etc/apache2/ssl/falconplus.key "
            "-out /etc/apache2/ssl/falconplus.crt "
            "-subj '/CN=falconplus.ir'",
            shell=True,
        )
    new = '''<IfModule mod_ssl.c>
<VirtualHost 127.0.0.1:4443>
    ServerName falconplus.ir
    DocumentRoot /var/www/html
    SSLEngine on
    SSLCertificateFile /etc/apache2/ssl/falconplus.crt
    SSLCertificateKeyFile /etc/apache2/ssl/falconplus.key
    <Directory /var/www/html>
        Require all granted
    </Directory>
</VirtualHost>
</IfModule>
'''
    Path("/etc/apache2/sites-enabled/falconplus-ssl.conf").write_text(new)
    Path("/etc/apache2/sites-available/falconplus-ssl.conf").write_text(new)
    subprocess.check_call(["a2enmod", "ssl"])
    print(subprocess.check_output("apachectl configtest 2>&1", shell=True).decode())
    subprocess.check_call(["systemctl", "restart", "apache2"])
    time.sleep(2)
    print(subprocess.check_output(
        "curl -skI https://127.0.0.1:4443/ -H 'Host: falconplus.ir' -o /dev/null -w 'https4443:%{http_code}\\n' --max-time 5; "
        "echo | openssl s_client -connect 127.0.0.1:4443 -servername falconplus.ir 2>/dev/null | openssl x509 -noout -subject -dates 2>/dev/null || true",
        shell=True,
    ).decode())

print("=== public site ===")
print(subprocess.check_output(
    "curl -skI https://falconplus.ir/ -o /dev/null -w 'site:%{http_code}\\n' --max-time 10 || true",
    shell=True,
).decode())

print("=== single xray? ===")
print(subprocess.check_output("ss -lntp | grep -E ':(443|2087|4443)\\s' || true", shell=True).decode())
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
        with sftp.file("/tmp/fix_apache_4443.py", "w") as f:
            f.write(REMOTE)
        sftp.close()
        stdin, stdout, stderr = c.exec_command("python3 /tmp/fix_apache_4443.py", timeout=120)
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
