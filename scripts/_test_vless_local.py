#!/usr/bin/env python3
"""Local VLESS Reality smoke test against 127.0.0.1:443."""
from __future__ import annotations

import sys

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REMOTE = r"""
import json, subprocess, time, tempfile, os
from pathlib import Path

# Client config that dials local Reality and fetches https://www.google.com/generate_204
client = {
  "log": {"loglevel": "warning"},
  "inbounds": [{
    "listen": "127.0.0.1",
    "port": 18081,
    "protocol": "http",
    "settings": {},
    "tag": "http-in"
  }],
  "outbounds": [{
    "protocol": "vless",
    "settings": {
      "vnext": [{
        "address": "127.0.0.1",
        "port": 443,
        "users": [{
          "id": "777ced7d-1e17-4aea-930f-5c6312f229c6",
          "encryption": "none",
          "flow": ""
        }]
      }]
    },
    "streamSettings": {
      "network": "tcp",
      "security": "reality",
      "realitySettings": {
        "serverName": "falconplus.ir",
        "fingerprint": "chrome",
        "publicKey": "0q4r3BA0r7mJ4Sn5-Eyxrzsx_MxeHTU9ynZiFtXZ2Bc",
        "shortId": "aabbccddeeff0011",
        "spiderX": ""
      }
    },
    "tag": "proxy"
  }, {
    "protocol": "freedom",
    "tag": "direct"
  }]
}

Path("/tmp/vless_test_client.json").write_text(json.dumps(client, indent=2))

# kill old test client
subprocess.call("pkill -f 'vless_test_client.json' || true", shell=True)
time.sleep(1)

# start client in background
proc = subprocess.Popen(
    ["/var/lib/marzban/xray-core/xray", "run", "-c", "/tmp/vless_test_client.json"],
    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
)
time.sleep(2)

print("=== curl via local proxy ===")
try:
    out = subprocess.check_output(
        "curl -sS -o /dev/null -w 'google:%{http_code} time:%{time_total}\\n' "
        "-x http://127.0.0.1:18081 --max-time 20 https://www.google.com/generate_204; "
        "curl -sS -o /dev/null -w 'cf:%{http_code} time:%{time_total}\\n' "
        "-x http://127.0.0.1:18081 --max-time 20 https://1.1.1.1/cdn-cgi/trace || true",
        shell=True, stderr=subprocess.STDOUT
    ).decode()
    print(out)
except Exception as e:
    print("curl err", e)

# also try empty shortId and 1234 sid variants quickly
proc.terminate()
try:
    proc.wait(timeout=3)
except Exception:
    proc.kill()

# show last client log
if proc.stdout:
    try:
        print("client log", proc.stdout.read()[-2000:])
    except Exception:
        pass

print("=== site still ===")
print(subprocess.check_output(
    "curl -skI https://falconplus.ir/ -o /dev/null -w 'site:%{http_code}\\n' --max-time 10",
    shell=True,
).decode())

print("=== online users ===")
import urllib.request
data = b"username=ashkanamir&password=F%40lC0n%23Adm1n%212026"
tok = json.load(urllib.request.urlopen(urllib.request.Request(
    "http://127.0.0.1:8000/api/admin/token", data=data,
    headers={"Content-Type":"application/x-www-form-urlencoded"}, method="POST"), timeout=20))["access_token"]
sysinfo = json.load(urllib.request.urlopen(urllib.request.Request(
    "http://127.0.0.1:8000/api/system", headers={"Authorization":"Bearer "+tok}), timeout=20))
print("online", sysinfo.get("online_users"), "active", sysinfo.get("users_active"))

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
        with sftp.file("/tmp/test_vless_local.py", "w") as f:
            f.write(REMOTE)
        sftp.close()
        stdin, stdout, stderr = c.exec_command("python3 /tmp/test_vless_local.py", timeout=90)
        stdout.channel.settimeout(90)
        print(stdout.read().decode("utf-8", "replace"))
        err = stderr.read().decode("utf-8", "replace")
        if err.strip():
            print("---STDERR---")
            print(err[-2000:])
    finally:
        c.close()


if __name__ == "__main__":
    main()
