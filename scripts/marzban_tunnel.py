"""Local port-forward to the VPS Marzban API (127.0.0.1:8000 on the server).

The Marzban API is only proxied on the server's loopback, so a local dev machine
cannot reach it through the public domain. This exposes it on
127.0.0.1:18000 (configurable) the same way production sees it.

Run in the background while developing:
    python scripts/marzban_tunnel.py

Then set MARZBAN_URL=http://127.0.0.1:18000 in falconvpn_bot/.env and
falconvpn_admin/.env
"""
from __future__ import annotations

import os
from pathlib import Path

import select
import socket
import socketserver
import sys
import threading
import time

import paramiko

HOST = "76.13.146.52"
USER = "root"
PASSWORD = os.getenv("FALCON_VPS_PASSWORD", "")
if not PASSWORD:
    _secret = Path(__file__).resolve().parent / ".vps_password"
    if _secret.exists():
        PASSWORD = _secret.read_text(encoding="utf-8").strip()
if not PASSWORD:
    raise SystemExit("set FALCON_VPS_PASSWORD or create scripts/.vps_password")
LOCAL_PORT = 18000
REMOTE_HOST = "127.0.0.1"
REMOTE_PORT = 8000

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

_client: paramiko.SSHClient | None = None
_lock = threading.Lock()


def get_transport() -> paramiko.Transport:
    """One shared SSH transport, reconnected on demand."""
    global _client
    with _lock:
        if _client is not None:
            transport = _client.get_transport()
            if transport is not None and transport.is_active():
                return transport
            try:
                _client.close()
            except Exception:  # noqa: BLE001
                pass
            _client = None

        print("[tunnel] connecting to VPS...", flush=True)
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        client.connect(HOST, username=USER, password=PASSWORD, timeout=20,
                       look_for_keys=False, allow_agent=False)
        transport = client.get_transport()
        transport.set_keepalive(30)
        _client = client
        print(f"[tunnel] ssh up; forwarding 127.0.0.1:{LOCAL_PORT} -> {HOST}:{REMOTE_HOST}:{REMOTE_PORT}", flush=True)
        return transport


def pipe(sock: socket.socket, channel: paramiko.Channel) -> None:
    try:
        while True:
            r, _, _ = select.select([sock, channel], [], [], 60)
            if sock in r:
                data = sock.recv(65536)
                if not data:
                    break
                channel.sendall(data)
            if channel in r:
                data = channel.recv(65536)
                if not data:
                    break
                sock.sendall(data)
    except Exception:  # noqa: BLE001
        pass
    finally:
        try:
            channel.close()
        except Exception:  # noqa: BLE001
            pass
        try:
            sock.close()
        except Exception:  # noqa: BLE001
            pass


class Handler(socketserver.BaseRequestHandler):
    def handle(self) -> None:
        for attempt in range(3):
            try:
                transport = get_transport()
                channel = transport.open_channel(
                    "direct-tcpip", (REMOTE_HOST, REMOTE_PORT), self.request.getpeername()
                )
                pipe(self.request, channel)
                return
            except Exception as exc:  # noqa: BLE001
                print(f"[tunnel] open failed ({type(exc).__name__}: {exc}), retry {attempt + 1}/3", flush=True)
                time.sleep(1.5)


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def main() -> None:
    get_transport()
    with Server(("127.0.0.1", LOCAL_PORT), Handler) as server:
        print(f"[tunnel] listening on 127.0.0.1:{LOCAL_PORT}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("[tunnel] stopped", flush=True)
