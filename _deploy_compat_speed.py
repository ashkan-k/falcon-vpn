#!/usr/bin/env python3
"""Deploy bot compatibility/speed fixes + safe server tuning + strip Vision from users."""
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


REMOTE_DEPLOY = r'''
set -euo pipefail
mkdir -p /root/falcon-bot-backups
STAMP=$(date +%Y%m%d_%H%M%S)
tar -czf /root/falcon-bot-backups/pre_compat_$STAMP.tgz -C /root/falcon-bot . || true
cp /root/falcon-bot/.env /tmp/falcon-bot-env.bak
tar -xzf /tmp/falcon-bot-update.tgz -C /root/falcon-bot
cp /tmp/falcon-bot-env.bak /root/falcon-bot/.env
rm -f /root/falcon-bot/.bot.lock /tmp/falcon_xray_changed

# --- Safe kernel / TCP tuning (idempotent) ---
mkdir -p /etc/sysctl.d
cat > /etc/sysctl.d/99-falcon-speed.conf <<'SYS'
# Falcon VPN — safe throughput tuning
net.core.default_qdisc = fq
net.ipv4.tcp_congestion_control = bbr
net.core.rmem_max = 16777216
net.core.wmem_max = 16777216
net.ipv4.tcp_rmem = 4096 87380 16777216
net.ipv4.tcp_wmem = 4096 65536 16777216
net.ipv4.tcp_fastopen = 3
net.ipv4.tcp_slow_start_after_idle = 0
net.ipv4.tcp_mtu_probing = 1
net.core.netdev_max_backlog = 16384
net.ipv4.tcp_keepalive_time = 600
net.ipv4.tcp_keepalive_intvl = 30
net.ipv4.tcp_keepalive_probes = 5
SYS
sysctl --system >/tmp/sysctl_apply.log 2>&1 || sysctl -p /etc/sysctl.d/99-falcon-speed.conf || true
echo "cong=$(sysctl -n net.ipv4.tcp_congestion_control 2>/dev/null || echo ?)"
echo "qdisc=$(sysctl -n net.core.default_qdisc 2>/dev/null || echo ?)"

# --- Soft-tune xray sockopt/DNS only if needed ---
XRAY=/var/lib/marzban/xray_config.json
if [ -f "$XRAY" ]; then
  cp -a "$XRAY" "/root/falcon-bot-backups/xray_config_$STAMP.json"
  python3 - <<'PY'
import json
from pathlib import Path
p = Path("/var/lib/marzban/xray_config.json")
data = json.loads(p.read_text(encoding="utf-8"))
changed = False
for ib in data.get("inbounds") or []:
    stream = ib.setdefault("streamSettings", {})
    sock = stream.setdefault("sockopt", {})
    for k, v in (("tcpNoDelay", True), ("tcpKeepAliveIdle", 100), ("tcpKeepAliveInterval", 30)):
        if sock.get(k) != v:
            sock[k] = v
            changed = True
dns = data.setdefault("dns", {})
servers = dns.get("servers")
if not servers:
    dns["servers"] = ["1.1.1.1", "8.8.8.8", "localhost"]
    changed = True
if changed:
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    Path("/tmp/falcon_xray_changed").write_text("1", encoding="utf-8")
    print("XRAY_UPDATED")
else:
    print("XRAY_OK")
PY
fi

systemctl restart falcon-bot
sleep 3
systemctl is-active falcon-bot

# Verify code landed
/root/falcon-bot/venv/bin/python - <<'PY'
from marzban_api import SALE_FLOW, SALE_INBOUND_TAGS
from utils.helpers import sanitize_config_name, extract_direct_link, build_marzban_username
assert SALE_FLOW == "", repr(SALE_FLOW)
assert "VLESS_REALITY_443" in SALE_INBOUND_TAGS
assert "VLESS_REALITY_2087" in SALE_INBOUND_TAGS
assert sanitize_config_name("ashkan_test13") == "ashkan_test13"
u = build_marzban_username(380721617, "ashkan_test13")
assert u == "falcon_380721617_ashkan_test13", u
link = extract_direct_link({"links":[
  "vless://u@h:2087?security=reality&flow=xtls-rprx-vision#a",
  "vless://u@h:443?security=reality&sni=www.cloudflare.com#b",
]})
assert "#b" in link, link
print("CODE_OK", SALE_FLOW, SALE_INBOUND_TAGS, u)
PY

# Strip Vision + attach both inbounds for existing falcon_* users
/root/falcon-bot/venv/bin/python - <<'PY'
import asyncio, os, sys
from dotenv import load_dotenv
load_dotenv("/root/falcon-bot/.env")
sys.path.insert(0, "/root/falcon-bot")
from marzban_api import MarzbanAPI

async def main():
    api = MarzbanAPI(
        os.getenv("MARZBAN_URL", "http://127.0.0.1:8000"),
        os.getenv("MARZBAN_USERNAME", "admin"),
        os.getenv("MARZBAN_PASSWORD", ""),
    )
    ok = await api.login()
    print("login", ok)
    if not ok:
        return
    await api._load_inbounds()
    print("inbounds", api.inbounds)
    users = await api.search_users("falcon_", limit=300)
    fixed = skipped = failed = 0
    samples = []
    for u in users:
        uname = str(u.get("username") or "")
        if not uname.startswith("falcon_"):
            continue
        proxies = u.get("proxies") or {}
        vless = proxies.get("vless") or {}
        flow = (vless.get("flow") or "") if isinstance(vless, dict) else ""
        ib = ((u.get("inbounds") or {}).get("vless")) or []
        need = (
            ("vision" in flow.lower())
            or ("VLESS_REALITY_2087" not in ib)
            or ("VLESS_REALITY_443" not in ib)
        )
        if not need:
            skipped += 1
            continue
        res = await api.normalize_sale_proxies(uname)
        if res:
            fixed += 1
            if len(samples) < 8:
                samples.append(uname)
        else:
            failed += 1
            print("FAIL", uname)
    print("normalize_done fixed=%s skipped=%s failed=%s samples=%s" % (fixed, skipped, failed, samples))
    for target in ("falcon_380721617_ashkantest",):
        data = await api.get_user(target)
        if not data:
            print("missing", target)
            continue
        print(
            "user", target,
            "flow=", (data.get("proxies") or {}).get("vless"),
            "inbounds=", (data.get("inbounds") or {}).get("vless"),
        )
        for link in (data.get("links") or [])[:2]:
            low = link.lower()
            print(" LINK443" if ":443" in low else " LINK", "vision" if "vision" in low else "novision", link[:140])
    await api.close()

asyncio.run(main())
PY

# Restart Marzban ONLY if xray config changed
if [ -f /tmp/falcon_xray_changed ]; then
  echo "restarting marzban for xray sockopt..."
  docker restart marzban >/dev/null 2>&1 || true
  sleep 5
fi
curl -sS -o /dev/null -w 'marzban:%{http_code}\n' --max-time 10 http://127.0.0.1:8000/dashboard/ || true
systemctl is-active falcon-bot
journalctl -u falcon-bot --no-pager -n 30 | tail -30
echo DEPLOY_COMPAT_OK
'''


def run(client: paramiko.SSHClient, cmd: str, timeout: int = 300) -> str:
    stdin, stdout, stderr = client.exec_command(cmd, timeout=timeout, get_pty=True)
    out = stdout.read().decode("utf-8", "replace")
    err = stderr.read().decode("utf-8", "replace")
    if err.strip():
        out += "\nSTDERR:\n" + err[-2000:]
    return out


def main() -> None:
    data = pack_bot()
    print("packed_bytes", len(data))
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username="root", password=PASSWORD, timeout=25, allow_agent=False, look_for_keys=False)

    probe = run(
        c,
        "/root/falcon-bot/venv/bin/python - <<'PY'\n"
        "import inspect\n"
        "from telegram.request import HTTPXRequest\n"
        "from telegram.ext import Application\n"
        "print('HTTPX', inspect.signature(HTTPXRequest.__init__))\n"
        "b=Application.builder()\n"
        "print('builder_timeouts', [m for m in dir(b) if 'timeout' in m.lower()])\n"
        "import telegram, httpx\n"
        "print('versions', telegram.__version__, httpx.__version__)\n"
        "PY",
        timeout=60,
    )
    print("=== PROBE ===")
    print(probe)

    sftp = c.open_sftp()
    with sftp.file("/tmp/falcon-bot-update.tgz", "wb") as f:
        f.write(data)
    with sftp.file("/tmp/deploy_compat_speed.sh", "w") as f:
        f.write(REMOTE_DEPLOY)
    sftp.chmod("/tmp/deploy_compat_speed.sh", 0o755)
    sftp.close()

    print("=== DEPLOY ===")
    out = run(c, "bash /tmp/deploy_compat_speed.sh 2>&1 | tee /tmp/deploy_compat_out.log", timeout=360)
    print(out[-14000:] if len(out) > 14000 else out)
    c.close()


if __name__ == "__main__":
    main()
