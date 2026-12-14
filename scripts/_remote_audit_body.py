# Executed ON the server only. Read-only collectors.
import json
import os
import re
import sqlite3
import subprocess
import traceback
from datetime import datetime
from pathlib import Path


def sh(cmd, timeout=90):
    try:
        p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        out = (p.stdout or "") + (("\n" + p.stderr) if p.stderr else "")
        if p.returncode != 0 and not out.strip():
            out = f"[exit {p.returncode}] (no output)"
        elif p.returncode != 0:
            out = out.rstrip() + f"\n[exit {p.returncode}]"
        return out.strip()
    except Exception as e:
        return f"[ERROR] {type(e).__name__}: {e}"


def redact(text: str) -> str:
    if not text:
        return text
    t = text
    t = re.sub(r'(?i)("privateKey"\s*:\s*")[^"]+"', r'\1[REDACTED]"', t)
    t = re.sub(r'(?i)(privateKey["\s:=]+)[A-Za-z0-9_\-+/=]{16,}', r'\1[REDACTED]', t)
    t = re.sub(r'(?i)("password"\s*:\s*")[^"]+"', r'\1[REDACTED]"', t)
    t = re.sub(
        r"(?i)(PASSWORD|SECRET|TOKEN|API_KEY|BOT_TOKEN|SECRET_KEY)\s*=\s*.+",
        r"\1=[REDACTED]",
        t,
    )
    t = re.sub(
        r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b",
        "[REDACTED-UUID]",
        t,
    )
    t = re.sub(r"(?i)(vless|vmess|trojan|ss)://\S+", r"\1://[REDACTED]", t)
    t = re.sub(r"(?i)(bearer\s+)[A-Za-z0-9\-_\.]+", r"\1[REDACTED]", t)
    return t


def section(title):
    print("\n" + "=" * 20 + f" {title} " + "=" * 20)


def head(s, n=80):
    lines = (s or "").splitlines()
    if len(lines) <= n:
        return s
    return "\n".join(lines[:n] + [f"... [{len(lines) - n} more lines truncated]"])


print("AUDIT_START", datetime.utcnow().isoformat() + "Z")
print("HOST", sh("hostname; hostname -I | awk '{print $1}'"))

section("1_RESOURCES")
print("--- free -h ---")
print(sh("free -h"))
print("--- swapon --show ---")
print(sh("swapon --show") or "(empty / no swap)")
print("--- nproc ---")
print(sh("nproc"))
print("--- uptime ---")
print(sh("uptime"))
print("--- df -h ---")
print(sh("df -h"))
print("--- docker stats --no-stream ---")
print(sh("docker stats --no-stream"))
print("--- ps aux --sort=-%mem | head -15 ---")
print(sh("ps aux --sort=-%mem | head -15"))
print("--- dmesg OOM ---")
print(sh('dmesg -T 2>/dev/null | grep -i -E "oom|killed process" | tail -20') or "(none)")

section("2_XRAY")
cfg_path = Path("/var/lib/marzban/xray_config.json")
try:
    cfg = json.loads(cfg_path.read_text())
    print("--- xray version ---")
    print(sh("/var/lib/marzban/xray-core/xray version 2>/dev/null || true"))
    print("--- inbounds summary ---")
    for ib in cfg.get("inbounds", []):
        ss = ib.get("streamSettings") or {}
        rs = ss.get("realitySettings") or {}
        settings = ib.get("settings") or {}
        clients = settings.get("clients") or []
        flows = {}
        for c in clients:
            f = c.get("flow", "")
            key = f if f else "(empty)"
            flows[key] = flows.get(key, 0) + 1
        print(
            json.dumps(
                {
                    "tag": ib.get("tag"),
                    "protocol": ib.get("protocol"),
                    "port": ib.get("port"),
                    "listen": ib.get("listen"),
                    "network": ss.get("network"),
                    "security": ss.get("security"),
                    "sniffing": ib.get("sniffing"),
                    "dest": rs.get("dest"),
                    "xver": rs.get("xver"),
                    "serverNames": rs.get("serverNames"),
                    "shortIds_count": len(rs.get("shortIds") or []),
                    "privateKey": "[REDACTED]" if rs.get("privateKey") else None,
                    "publicKey": rs.get("publicKey"),
                    "clients_in_file": len(clients),
                    "flows_in_file": flows,
                },
                ensure_ascii=False,
            )
        )
    print("--- outbounds ---")
    print(
        json.dumps(
            [{"tag": o.get("tag"), "protocol": o.get("protocol")} for o in cfg.get("outbounds", [])],
            ensure_ascii=False,
        )
    )
    print("--- routing ---")
    print(redact(json.dumps(cfg.get("routing"), indent=2, ensure_ascii=False)))
    print("--- dns ---")
    print(json.dumps(cfg.get("dns"), indent=2))
    routing_s = json.dumps(cfg.get("routing") or {})
    print("--- has geoip:private ---", "geoip:private" in routing_s)
    print("--- has bittorrent ---", ("bittorrent" in routing_s.lower()) or ("BitTorrent" in routing_s))
    print("--- routing rules raw ---")
    print(redact(json.dumps((cfg.get("routing") or {}).get("rules") or [], indent=2, ensure_ascii=False)))
except Exception as e:
    print("[ERROR] xray config", e)
    traceback.print_exc()

print("--- DB flow distribution (active users) ---")
try:
    conn = sqlite3.connect("file:/var/lib/marzban/db.sqlite3?mode=ro", uri=True)
    rows = conn.execute(
        "SELECT settings FROM proxies p JOIN users u ON u.id=p.user_id WHERE u.status='active'"
    ).fetchall()
    flows = {}
    for (s,) in rows:
        try:
            d = json.loads(s) if isinstance(s, str) else s
            f = (d or {}).get("flow") or "(empty)"
        except Exception:
            f = "(parse_error)"
        flows[f] = flows.get(f, 0) + 1
    print(flows)
    conn.close()
except Exception as e:
    print("[ERROR]", e)

section("3_MARZBAN_DOCKER")
print("--- docker-compose.yml ---")
print(sh("cat /opt/marzban/docker-compose.yml"))
print("--- .env redacted ---")
env = Path("/opt/marzban/.env").read_text() if Path("/opt/marzban/.env").exists() else ""
for line in env.splitlines():
    if not line.strip() or line.strip().startswith("#"):
        continue
    if re.search(r"(?i)password|secret|token|key|api", line) and "=" in line:
        print(line.split("=", 1)[0] + "=[REDACTED]")
    else:
        print(line)
print("--- docker ps ---")
print(sh("docker ps -a --no-trunc"))
print("--- docker inspect ---")
print(
    sh(
        "docker inspect marzban-marzban-1 --format "
        "'NetworkMode={{.HostConfig.NetworkMode}} "
        "PortBindings={{json .HostConfig.PortBindings}} "
        "Ulimits={{json .HostConfig.Ulimits}} "
        "Image={{.Config.Image}} Pid={{.State.Pid}}' 2>&1"
    )
)
print(
    sh(
        "docker inspect marzban-marzban-1 --format "
        "'NanoCpus={{.HostConfig.NanoCpus}} Memory={{.HostConfig.Memory}} "
        "Privileged={{.HostConfig.Privileged}} CapAdd={{json .HostConfig.CapAdd}} "
        "CapDrop={{json .HostConfig.CapDrop}} RestartPolicy={{json .HostConfig.RestartPolicy}}' 2>&1"
    )
)
print("--- iptables nat docker ---")
print(sh("iptables -t nat -S 2>/dev/null | grep -i docker || echo '(no docker nat lines or no perm)'"))
print("--- container LimitNOFILE ---")
print(
    sh(
        "pid=$(docker inspect -f '{{.State.Pid}}' marzban-marzban-1 2>/dev/null); "
        "echo PID=$pid; "
        'if [ -n "$pid" ] && [ "$pid" != 0 ]; then '
        'cat /proc/$pid/limits 2>/dev/null | grep -i "open files"; fi'
    )
)

section("4_APACHE")
print("--- apache2ctl -S ---")
print(sh("apache2ctl -S 2>&1"))
print("--- modules ---")
print(sh('apache2ctl -M 2>&1 | grep -E "http2|ssl|proxy|remoteip|headers|rewrite"'))
print("--- falconplus.conf ---")
print(redact(sh("cat /etc/apache2/sites-enabled/falconplus.conf 2>&1")))
print("--- falconplus-ssl.conf ---")
print(redact(sh("cat /etc/apache2/sites-enabled/falconplus-ssl.conf 2>&1")))
ssl = (
    Path("/etc/apache2/sites-enabled/falconplus-ssl.conf").read_text()
    if Path("/etc/apache2/sites-enabled/falconplus-ssl.conf").exists()
    else ""
)
http = (
    Path("/etc/apache2/sites-enabled/falconplus.conf").read_text()
    if Path("/etc/apache2/sites-enabled/falconplus.conf").exists()
    else ""
)
both = ssl + "\n" + http
print("Options Indexes present:", "Indexes" in both)
print("falcon-media Alias present:", ("falcon-media" in both))
print("Require all granted count:", both.count("Require all granted"))
print("dashboard auth/IP restriction in apache conf:", bool(re.search(r"dashboard", both, re.I)))
print("Explicit AuthType near /api/ or /dashboard/ or /falcon/:", bool(re.search(r"AuthType|Require\s+ip|Allow from", both, re.I)))
print("Protocols/h2 string in vhosts:", ("h2" in both.lower()) or ("Protocols" in both))
print("--- ssl/protocol global ---")
print(sh("grep -R -n -E 'Protocols|SSLProtocol|SSLEngine|SSLCipher' /etc/apache2/ 2>/dev/null | grep -v '.dpkg' | head -40"))
print("--- receipts listing ---")
print(sh("ls -la /var/lib/falcon/media/receipts/ 2>&1 | head -40"))
print(sh("ls /var/lib/falcon/media/receipts/ 2>/dev/null | head -30"))
print("--- http2 module ---")
print(sh("apache2ctl -M 2>&1 | grep http2 || echo 'http2 module NOT loaded'"))

section("5_NETWORK")
print("--- ss -lntup ---")
print(sh("ss -lntup"))
print("--- ufw status verbose ---")
print(sh("ufw status verbose"))
print("--- iptables -S ---")
print(head(sh("iptables -S"), 80))
print("--- iptables -t mangle -S ---")
print(sh("iptables -t mangle -S"))
print("--- ip6tables -S ---")
print(head(sh("ip6tables -S"), 60))
print("--- falcon-mss-upload.sh ---")
print(sh("cat /usr/local/sbin/falcon-mss-upload.sh 2>&1"))
print("--- sysctl tcp ---")
print(
    sh(
        'sysctl -a 2>/dev/null | grep -E "tcp_congestion|default_qdisc|rmem|wmem|mtu_probing|somaxconn|slow_start|fastopen|ecn" | head -80'
    )
)
print("--- /etc/sysctl.d ---")
print(sh("ls -la /etc/sysctl.d/"))
print(sh("grep -R -n -E 'bbr|qdisc|rmem|wmem|somaxconn|fastopen|ecn|mtu' /etc/sysctl.d/ 2>/dev/null | head -60 || true"))
print("--- tc qdisc ---")
print(sh("tc qdisc show dev eth0 2>&1"))
print("--- ethtool ---")
print(sh("ethtool -k eth0 2>&1 | grep -E 'offload|gso|gro|tso' || echo 'ethtool missing or failed'"))

section("6_SSH")
print("--- sshd -T ---")
print(
    sh(
        'sshd -T 2>/dev/null | grep -E "passwordauthentication|permitrootlogin|pubkeyauthentication|port|permitemptypasswords|maxauthtries|x11forwarding"'
    )
)
print("--- fail2ban ---")
print(sh("systemctl status fail2ban --no-pager 2>&1 | head -15 || true"))
print("--- crowdsec ---")
print(sh("systemctl status crowdsec --no-pager 2>&1 | head -15 || true"))
print("--- last -n 20 ---")
print(sh("last -n 20 2>&1"))
print("--- lastb head ---")
print(sh("lastb 2>&1 | head -20 || true"))
print("--- falcon service User/ExecStart ---")
print(sh("systemctl show falcon-bot falcon-admin falcon-sub-inject -p Id,User,Group,ExecStart,FragmentPath --no-pager 2>&1"))

section("7_SERVICES")
for svc in [
    "falcon-admin",
    "falcon-bot",
    "falcon-sub-inject",
    "falcon-fq-bbr",
    "falcon-mss-upload",
    "apache2",
    "docker",
    "falcon-hysteria2",
]:
    print(f"--- status {svc} ---")
    print(sh(f"systemctl status {svc} --no-pager -l 2>&1 | head -25"))
print("--- falcon-443-guard.sh ---")
print(sh("cat /usr/local/bin/falcon-443-guard.sh 2>&1"))
print("--- crontab -l ---")
print(sh("crontab -l 2>&1"))
print("--- /etc/cron.d falcon ---")
print(sh("ls -la /etc/cron.d/; cat /etc/cron.d/falcon-443-guard 2>&1"))
print("--- journalctl warnings 3d ---")
print(
    redact(
        head(
            sh(
                'journalctl -u falcon-bot -u falcon-admin -u falcon-sub-inject -p warning --since "3 days ago" --no-pager 2>&1 | tail -80'
            ),
            100,
        )
    )
)
print("--- docker logs marzban ---")
print(redact(head(sh("docker logs marzban-marzban-1 --tail 100 2>&1"), 120)))
print("--- cisia_monitor ---")
print(sh("ps -ef | grep -i cisia | grep -v grep; ls -la /opt/cisia_monitor 2>&1 | head -20; screen -ls 2>&1 | head -20"))

section("8_DJANGO")
print("--- config dir ---")
print(sh("ls -la /opt/falcon-admin/config/ 2>&1"))
settings_files = list(Path("/opt/falcon-admin").glob("**/settings*.py"))
print("settings files:", [str(p) for p in settings_files])
for p in settings_files:
    text = p.read_text(errors="replace")
    print(f"--- analyze {p} ---")
    for key in [
        "DEBUG",
        "ALLOWED_HOSTS",
        "SECRET_KEY",
        "CSRF_COOKIE_SECURE",
        "SESSION_COOKIE_SECURE",
        "SESSION_COOKIE_HTTPONLY",
        "CSRF_COOKIE_HTTPONLY",
        "SECURE_SSL_REDIRECT",
        "SECURE_HSTS",
        "X_FRAME_OPTIONS",
        "MEDIA_ROOT",
        "MEDIA_URL",
    ]:
        for line in text.splitlines():
            if key in line and not line.strip().startswith("#"):
                if "SECRET_KEY" in line:
                    from_env = ("os.environ" in line) or ("env(" in line) or ("getenv" in line)
                    print("SECRET_KEY_FROM_ENV=", from_env)
                    print("SECRET_KEY_LINE=", re.sub(r"['\"].*['\"]", "'[REDACTED]'", line)[:220])
                else:
                    print(line[:240])
print("--- .env keys ---")
envp = Path("/opt/falcon-admin/.env")
if envp.exists():
    for line in envp.read_text().splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k = line.split("=", 1)[0]
            if re.search(r"(?i)secret|pass|token|key", k):
                print(k + "=[REDACTED]")
            else:
                print(k + "=(set)")
print("--- login / 2FA / rate limit grep ---")
print(
    sh(
        "grep -R -n -i -E 'ratelimit|axes|otp|2fa|two_factor|django_otp|login_attempt|Throttle' "
        "/opt/falcon-admin --include='*.py' 2>/dev/null | head -40 || true"
    )
)
print("--- media receipts serving ---")
print(
    sh(
        "grep -R -n -i -E 'receipt|MEDIA|media/receipts|FileResponse|login_required|LoginRequired' "
        "/opt/falcon-admin --include='*.py' --include='*.html' 2>/dev/null | head -50 || true"
    )
)
print("--- Django version / requirements ---")
print(sh("cat /opt/falcon-admin/requirements.txt 2>&1"))
print(sh("/opt/falcon-admin/.venv/bin/python -c 'import django; print(django.get_version())' 2>&1"))
print("--- pip outdated head ---")
print(sh("/opt/falcon-admin/.venv/bin/pip list --outdated 2>&1 | head -25"))

section("9_SUB_HOSTS")
sample_user = None
try:
    conn = sqlite3.connect("file:/var/lib/marzban/db.sqlite3?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    print("--- hosts ---")
    for r in conn.execute(
        "SELECT id, remark, address, port, inbound_tag, is_disabled FROM hosts ORDER BY id"
    ):
        print(dict(r))
    print("--- user counts ---")
    print([dict(x) for x in conn.execute("SELECT status, count(*) AS c FROM users GROUP BY status")])
    print("total_users", conn.execute("SELECT count(*) FROM users").fetchone()[0])
    u = conn.execute(
        "SELECT username FROM users WHERE status='active' ORDER BY id DESC LIMIT 1"
    ).fetchone()
    sample_user = u["username"] if u else None
    print("sample_active_username_for_sub_test", sample_user)
    conn.close()
except Exception as e:
    print("[ERROR] db", e)

print("--- listen ports vs host tags ---")
print(sh("ss -lnt | grep -E ':443|:2087|:2088|:2096|:8443' || true"))

# Subscription content via Marzban API using credentials from env without printing them
print("--- subscription / user links via API (redacted) ---")
try:
    import urllib.request
    import urllib.parse

    # Read admin creds from marzban .env without printing
    admin_user = None
    admin_pass = None
    for line in Path("/opt/marzban/.env").read_text().splitlines():
        if line.startswith("SUDO_USERNAME="):
            admin_user = line.split("=", 1)[1].strip().strip('"').strip("'")
        if line.startswith("SUDO_PASSWORD="):
            admin_pass = line.split("=", 1)[1].strip().strip('"').strip("'")
    # Fallback: try common env names
    for line in Path("/opt/marzban/.env").read_text().splitlines():
        if "USERNAME" in line and "=" in line and admin_user is None and not line.strip().startswith("#"):
            if "SUDO" in line or line.strip().startswith("USERNAME"):
                admin_user = line.split("=", 1)[1].strip().strip('"').strip("'")
        if "PASSWORD" in line and "=" in line and admin_pass is None and not line.strip().startswith("#"):
            if "SUDO" in line or line.strip().startswith("PASSWORD"):
                admin_pass = line.split("=", 1)[1].strip().strip('"').strip("'")

    if not admin_user or not admin_pass:
        # try from docker env
        denv = sh("docker exec marzban-marzban-1 env")
        for line in denv.splitlines():
            if line.startswith("SUDO_USERNAME="):
                admin_user = line.split("=", 1)[1]
            if line.startswith("SUDO_PASSWORD="):
                admin_pass = line.split("=", 1)[1]

    if admin_user and admin_pass and sample_user:
        data = urllib.parse.urlencode({"username": admin_user, "password": admin_pass}).encode()
        req = urllib.request.Request(
            "http://127.0.0.1:8000/api/admin/token",
            data=data,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            method="POST",
        )
        tok = json.load(urllib.request.urlopen(req, timeout=20))["access_token"]
        u = json.load(
            urllib.request.urlopen(
                urllib.request.Request(
                    f"http://127.0.0.1:8000/api/user/{sample_user}",
                    headers={"Authorization": "Bearer " + tok},
                ),
                timeout=20,
            )
        )
        links = u.get("links") or []
        print("sample_user", sample_user)
        print("links_count", len(links))
        for L in links:
            # classify by port/inbound hint without leaking uuid
            red = redact(L)
            port = "?"
            m = re.search(r"@[^:]+:(\d+)", L)
            if m:
                port = m.group(1)
            remark = ""
            if "#" in L:
                remark = urllib.parse.unquote(L.split("#", 1)[1])[:80]
            print({"port": port, "remark": remark, "link_redacted": red[:120]})
        sub = u.get("subscription_url")
        print("subscription_url_redacted", redact(sub) if sub else None)
    else:
        print("skip_api_links: missing admin creds or sample user", bool(admin_user), bool(admin_pass), sample_user)
except Exception as e:
    print("[ERROR] api links", type(e).__name__, e)

section("10_SSL")
print("--- certbot certificates ---")
print(sh("certbot certificates 2>&1"))
print("--- certbot timers ---")
print(sh("systemctl list-timers --all 2>&1 | grep -i certbot || true"))
print("--- certbot renew dry-run ---")
print(head(sh("certbot renew --dry-run 2>&1", timeout=180), 100))

section("11_BACKUP")
print("--- falcon-admin-backups ---")
print(sh("ls -lah /opt/falcon-admin-backups 2>&1"))
print("--- marzban data dates ---")
print(sh("ls -lah /var/lib/marzban 2>&1 | head -60"))
print("--- backup cron/rsync/rclone ---")
print(
    sh(
        "crontab -l 2>&1; grep -R -n -iE 'rsync|rclone|backup|falcon-admin-backups' "
        "/etc/cron* /etc/systemd/system 2>/dev/null | head -40 || true"
    )
)
print("--- sqlite integrity mode=ro ---")
print(sh("sqlite3 'file:/var/lib/marzban/db.sqlite3?mode=ro' 'PRAGMA integrity_check;' 2>&1"))

section("12_SPEED")
print("--- which tools ---")
print(sh("which iperf3 speedtest-cli mtr 2>&1; type speedtest-cli iperf3 mtr 2>&1"))
print("--- speedtest ---")
print(sh("speedtest-cli --simple 2>&1", timeout=90))
print("--- ping 1.1.1.1 ---")
print(sh("ping -c 20 1.1.1.1 2>&1"))
print("--- mtr ---")
print(sh("mtr -rwzc 50 8.8.8.8 2>&1", timeout=180))

print("\nAUDIT_END", datetime.utcnow().isoformat() + "Z")
