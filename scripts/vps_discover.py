import paramiko

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(
    "76.13.146.52",
    username="root",
    password=os.environ.get("FALCON_VPS_PASSWORD", ""),
    timeout=20,
    allow_agent=False,
    look_for_keys=False,
)
cmds = [
    "ls -la /opt /var/www /root 2>/dev/null | head -100",
    "ls -la /opt/marzban /opt/Marzban /var/lib/marzban 2>/dev/null || true",
    "find /var/www /opt /root -maxdepth 4 -name wp-config.php 2>/dev/null",
    "find /opt /root /var/www /home -maxdepth 5 -type d \\( -name falconvpn_admin -o -name falconvpn_bot -o -name falcon-vpn \\) 2>/dev/null",
    "find /opt /root -maxdepth 4 \\( -name docker-compose.yml -o -name docker-compose.yaml \\) 2>/dev/null",
    "docker ps --format '{{.Names}} | {{.Image}} | {{.Ports}}' 2>/dev/null || true",
    "ls -la /etc/nginx/sites-enabled /etc/nginx/conf.d 2>/dev/null || true",
    "systemctl list-units --type=service --state=running 2>/dev/null | grep -Ei 'nginx|docker|mysql|mariadb|php|falcon|marzban' || true",
    "du -sh /opt/* /var/www/* /var/lib/marzban /root/* 2>/dev/null | sort -h | tail -50",
    "crontab -l 2>/dev/null || true",
]
for c in cmds:
    print("====", c)
    _stdin, stdout, stderr = ssh.exec_command(c, timeout=180)
    out = stdout.read().decode("utf-8", "replace")
    err = stderr.read().decode("utf-8", "replace")
    print(out[:5000])
    if err.strip():
        print("ERR:", err[:1000])
ssh.close()
