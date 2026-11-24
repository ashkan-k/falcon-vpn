"""Serve remaining critical parts over HTTP on VPS and download with urllib."""
from __future__ import annotations

import os
import sys
import time
import urllib.request
from pathlib import Path

import paramiko

HOST = "76.13.146.52"
PASSWORD = os.environ["VPS_SSH_PASSWORD"]
REMOTE_PARTS = "/tmp/ashkan-critical-parts"
LOCAL_PARTS = Path(r"E:\ashkanmasoumian-backup\critical_extra\critical-parts")
LOCAL_TGZ = Path(r"E:\ashkanmasoumian-backup\critical_extra\ashkan-critical.tgz")
HTTP_PORT = 8765
EXPECTED = 3058210304


def connect() -> paramiko.SSHClient:
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    for i in range(1, 10):
        try:
            c.connect(
                HOST,
                username="root",
                password=PASSWORD,
                timeout=90,
                banner_timeout=90,
                auth_timeout=90,
                allow_agent=False,
                look_for_keys=False,
            )
            t = c.get_transport()
            if t:
                t.set_keepalive(15)
            return c
        except Exception as exc:
            print(f"ssh fail {i}: {exc}")
            time.sleep(2 * i)
    raise RuntimeError("ssh failed")


def run(c: paramiko.SSHClient, cmd: str, timeout: int = 120) -> tuple[int, str, str]:
    _, out, err = c.exec_command(cmd, timeout=timeout)
    return (
        out.channel.recv_exit_status(),
        out.read().decode("utf-8", errors="replace"),
        err.read().decode("utf-8", errors="replace"),
    )


def download_http(name: str, dest: Path, expected: int) -> None:
    url = f"http://{HOST}:{HTTP_PORT}/{name}"
    tmp = dest.with_suffix(dest.suffix + ".partial")
    if tmp.exists():
        tmp.unlink()
    print(f"HTTP GET {url} -> {dest.name}")
    # Use proxy if set for local network; for direct VPS better clear proxies
    handlers = []
    # force no proxy for this host
    proxy_handler = urllib.request.ProxyHandler({})
    opener = urllib.request.build_opener(proxy_handler)
    req = urllib.request.Request(url, headers={"User-Agent": "falcon-backup/1.0"})
    with opener.open(req, timeout=600) as resp, open(tmp, "wb") as f:
        total = 0
        while True:
            chunk = resp.read(1024 * 1024)
            if not chunk:
                break
            f.write(chunk)
            total += len(chunk)
            if total % (20 * 1024 * 1024) < 1024 * 1024:
                print(f"  {name}: {total}/{expected}")
    if tmp.stat().st_size != expected:
        raise RuntimeError(f"size mismatch {tmp.stat().st_size} != {expected}")
    if dest.exists():
        dest.unlink()
    tmp.rename(dest)
    print(f"  OK {dest.stat().st_size}")


def main() -> int:
    LOCAL_PARTS.mkdir(parents=True, exist_ok=True)
    # clean tiny partials
    for p in LOCAL_PARTS.glob("*.partial"):
        if p.stat().st_size < 1024 * 1024:
            p.unlink()

    c = connect()
    # open firewall temporarily and start http.server
    run(c, f"ufw allow {HTTP_PORT}/tcp >/dev/null 2>&1 || true")
    run(c, f"pkill -f 'http.server {HTTP_PORT}' >/dev/null 2>&1 || true")
    # start server in background
    c.exec_command(
        f"cd {REMOTE_PARTS} && nohup python3 -m http.server {HTTP_PORT} > /tmp/crit-http.log 2>&1 & echo $!"
    )
    time.sleep(2)
    code, out, err = run(c, f"ss -tulpn | grep {HTTP_PORT} || true; ls -1 {REMOTE_PARTS}")
    print(out)

    sftp = c.open_sftp()
    remote = sorted(
        a.filename for a in sftp.listdir_attr(REMOTE_PARTS) if a.filename.startswith("part.")
    )
    sizes = {a.filename: a.st_size for a in sftp.listdir_attr(REMOTE_PARTS)}
    sftp.close()

    # download missing via HTTP (no proxy)
    old_http = os.environ.pop("HTTP_PROXY", None)
    old_https = os.environ.pop("HTTPS_PROXY", None)
    old_http2 = os.environ.pop("http_proxy", None)
    old_https2 = os.environ.pop("https_proxy", None)
    try:
        for name in remote:
            dest = LOCAL_PARTS / name
            expected = sizes[name]
            if dest.exists() and dest.stat().st_size == expected:
                print(f"OK {name}")
                continue
            for attempt in range(1, 6):
                try:
                    download_http(name, dest, expected)
                    break
                except Exception as exc:
                    print(f"  fail {attempt}: {exc}")
                    time.sleep(3 * attempt)
            else:
                print(f"FAILED {name}")
                run(c, f"pkill -f 'http.server {HTTP_PORT}' || true")
                c.close()
                return 1
    finally:
        if old_http is not None:
            os.environ["HTTP_PROXY"] = old_http
        if old_https is not None:
            os.environ["HTTPS_PROXY"] = old_https
        if old_http2 is not None:
            os.environ["http_proxy"] = old_http2
        if old_https2 is not None:
            os.environ["https_proxy"] = old_https2

    run(c, f"pkill -f 'http.server {HTTP_PORT}' || true; ufw delete allow {HTTP_PORT}/tcp >/dev/null 2>&1 || true")
    c.close()

    parts = sorted(LOCAL_PARTS.glob("part.*"))
    print(f"Assembling {len(parts)} parts")
    with open(LOCAL_TGZ, "wb") as out_f:
        for p in parts:
            with open(p, "rb") as in_f:
                while True:
                    chunk = in_f.read(8 * 1024 * 1024)
                    if not chunk:
                        break
                    out_f.write(chunk)
    final = LOCAL_TGZ.stat().st_size
    print(f"final={final} expected={EXPECTED} match={final==EXPECTED}")
    import tarfile

    with tarfile.open(LOCAL_TGZ, "r:gz") as tar:
        print("tar ok, members~ sample", [m.name for m in tar.getmembers()[:5]], "count", len(tar.getmembers()))
    print("CRITICAL COMPLETE")
    return 0 if final == EXPECTED else 2


if __name__ == "__main__":
    raise SystemExit(main())
