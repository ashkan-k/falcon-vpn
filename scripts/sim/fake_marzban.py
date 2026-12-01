"""سرور Marzban قلابی برای تست محلی ربات و صفحه راهنما (فقط 127.0.0.1)."""
from __future__ import annotations

import json
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "scripts" / "sim" / "state" / "marzban.json"

# دامنه/SNI قابل تغییر برای تست «بروزرسانی لینک»
DEMO_HOST = "de1.falcon-demo.net"
DEMO_SNI = "cdn.falcon-demo.net"
TAG = "VLESS_REALITY_443"
_LOCK = threading.Lock()


def _load() -> dict:
    if STATE.exists():
        try:
            return json.loads(STATE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"users": {}}


def _save(data: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def _link(username: str) -> str:
    uid = uuid.uuid5(uuid.NAMESPACE_DNS, username)
    return (
        f"vless://{uid}@{DEMO_HOST}:443"
        "?type=tcp&security=reality&pbk=xN2p8Qa7Lm4Kd9Rt&fp=chrome"
        f"&sni={DEMO_SNI}&flow=xtls-rprx-vision"
        f"#{username}"
    )


def _public(user: dict) -> dict:
    data = dict(user)
    data["links"] = [_link(user["username"])]
    data["subscription_url"] = f"https://sub.falcon-demo.net/sub/{user['username']}"
    return data


def _new_user(username: str, limit: int, days: int, status: str = "active") -> dict:
    used = 0 if limit == 0 else int(limit * 0.23)
    return {
        "username": username,
        "status": status,
        "used_traffic": used,
        "lifetime_used_traffic": used,
        "data_limit": int(limit),
        "expire": int(time.time()) + int(days) * 86400,
        "online_at": int(time.time()) - 240,
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "FakeMarzban/1.0"

    def log_message(self, fmt, *args):  # quiet
        pass

    def _send(self, payload, status: int = 200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except Exception:
            return {}

    def do_GET(self):  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        if path == "/api/inbounds":
            return self._send({"vless": [{"tag": TAG}], "vmess": [], "trojan": []})
        if path == "/api/users":
            query = parse_qs(parsed.query)
            search = (query.get("search") or [""])[0]
            limit = int((query.get("limit") or ["100"])[0])
            with _LOCK:
                data = _load()
            users = [
                _public(u)
                for name, u in data["users"].items()
                if not search or search in name
            ]
            users.sort(key=lambda u: u["username"], reverse=True)
            return self._send({"users": users[:limit], "total": len(users)})
        if path.startswith("/api/user/"):
            username = path.split("/api/user/", 1)[1]
            with _LOCK:
                data = _load()
            user = data["users"].get(username)
            if not user:
                return self._send({"detail": "User not found"}, 404)
            return self._send(_public(user))
        if path == "/api/admin/token":
            return self._send({"access_token": "demo-token"})
        return self._send({"detail": "not found"}, 404)

    def do_POST(self):  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        if path == "/api/admin/token":
            return self._send({"access_token": "demo-token", "token_type": "bearer"})
        if path == "/api/user":
            body = self._body()
            username = str(body.get("username") or "").strip()
            if not username:
                return self._send({"detail": "username required"}, 422)
            with _LOCK:
                data = _load()
                if username in data["users"]:
                    return self._send({"detail": "User already exists"}, 409)
                user = _new_user(
                    username,
                    int(body.get("data_limit") or 0),
                    max(1, int((int(body.get("expire") or 0) - time.time()) / 86400)),
                )
                user["expire"] = int(body.get("expire") or user["expire"])
                user["status"] = body.get("status") or "active"
                data["users"][username] = user
                _save(data)
            return self._send(_public(user), 200)
        if path.startswith("/api/user/") and path.endswith("/reset"):
            username = path[len("/api/user/") : -len("/reset")]
            with _LOCK:
                data = _load()
                user = data["users"].get(username)
                if not user:
                    return self._send({"detail": "User not found"}, 404)
                user["used_traffic"] = 0
                _save(data)
            return self._send({"detail": "reset"})
        if path == "/control/reset":
            with _LOCK:
                _save({"users": {}})
            return self._send({"ok": True})
        if path == "/control/seed_user":
            body = self._body()
            username = str(body.get("username") or "demo")
            with _LOCK:
                data = _load()
                data["users"][username] = _new_user(
                    username,
                    int(body.get("data_limit") or 50 * 1024**3),
                    int(body.get("days") or 30),
                    str(body.get("status") or "active"),
                )
                if body.get("used_traffic") is not None:
                    data["users"][username]["used_traffic"] = int(body["used_traffic"])
                _save(data)
            return self._send({"ok": True})
        if path == "/control/traffic":
            body = self._body()
            with _LOCK:
                data = _load()
                user = data["users"].get(str(body.get("username") or ""))
                if user:
                    user["used_traffic"] = int(body.get("used_traffic") or 0)
                    _save(data)
                    return self._send({"ok": True})
            return self._send({"detail": "not found"}, 404)
        if path == "/control/host":
            # عوض کردن دامنه/SNI برای تست رفرش لینک
            global DEMO_HOST, DEMO_SNI
            body = self._body()
            host = str(body.get("host") or "").strip()
            sni = str(body.get("sni") or "").strip()
            if host:
                DEMO_HOST = host
            if sni:
                DEMO_SNI = sni
            return self._send({"host": DEMO_HOST, "sni": DEMO_SNI})
        if path == "/control/host_info":
            return self._send({"host": DEMO_HOST, "sni": DEMO_SNI})
        return self._send({"detail": "not found"}, 404)

    def do_PUT(self):  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")
        if path.startswith("/api/user/"):
            username = path[len("/api/user/") :]
            body = self._body()
            with _LOCK:
                data = _load()
                user = data["users"].get(username)
                if not user:
                    return self._send({"detail": "User not found"}, 404)
                for key in ("status", "data_limit", "expire", "used_traffic"):
                    if key in body and body[key] is not None:
                        user[key] = int(body[key]) if key != "status" else body[key]
                _save(data)
            return self._send(_public(user))
        return self._send({"detail": "not found"}, 404)

    def do_DELETE(self):  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")
        if path.startswith("/api/user/"):
            username = path[len("/api/user/") :]
            with _LOCK:
                data = _load()
                if username not in data["users"]:
                    return self._send({"detail": "User not found"}, 404)
                data["users"].pop(username, None)
                _save(data)
            return self._send({"detail": "deleted"})
        return self._send({"detail": "not found"}, 404)


def main(port: int = 8099) -> None:
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"fake marzban on http://127.0.0.1:{port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    import sys

    main(int(sys.argv[1]) if len(sys.argv) > 1 else 8099)
