#!/usr/bin/env python3
"""Stdlib-only proxy for Marzban /sub/ that injects client-side TLS fragment.

No Flask. Server Reality/UUIDs/flow untouched.
"""
from __future__ import annotations

import base64
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import quote, urlparse
from urllib.request import Request, urlopen

UPSTREAM = "http://127.0.0.1:8000"
FRAGMENT = "100-200,10-20,tlshello"
LISTEN = ("127.0.0.1", 8012)


def inject_vless(link: str) -> str:
    if not link.startswith("vless://") or "fragment=" in link:
        return link
    # XHTTP/splithttp already handles upload path; fragment can break it
    if "type=xhttp" in link or "type=splithttp" in link or "type=httpupgrade" in link:
        return link
    # vision + fragment often fights on mobile clients; leave vision links clean
    if "flow=xtls-rprx-vision" in link:
        return link
    if "security=reality" not in link and "security=tls" not in link:
        return link
    try:
        main, remark = link.split("#", 1)
    except ValueError:
        main, remark = link, ""
    sep = "&" if "?" in main else "?"
    main = f"{main}{sep}fragment={quote(FRAGMENT, safe='')}"
    return f"{main}#{remark}" if remark else main


def inject_base64_links(text: str) -> str:
    raw = text.strip()
    try:
        decoded = base64.b64decode(raw).decode("utf-8", "replace")
        was_b64 = "vless://" not in raw
    except Exception:
        decoded = text
        was_b64 = False
    if "vless://" not in decoded:
        return text
    lines = [inject_vless(x.strip()) for x in decoded.splitlines() if x.strip()]
    out = "\n".join(lines) + "\n"
    return base64.b64encode(out.encode()).decode() if was_b64 else out


def inject_clash(text: str) -> str:
    if "fragment:" in text:
        return text
    lines = text.splitlines()
    out = []
    for i, line in enumerate(lines):
        out.append(line)
        if re.match(r"^\s*type:\s*vless\s*$", line):
            window = "\n".join(lines[i : i + 30])
            if "fragment:" not in window:
                indent = re.match(r"^(\s*)", line).group(1)
                out.append(f"{indent}fragment: {FRAGMENT}")
    return "\n".join(out) + ("\n" if text.endswith("\n") else "")


def inject_singbox(text: str) -> str:
    try:
        cfg = json.loads(text)
    except Exception:
        return text
    for o in cfg.get("outbounds") or []:
        if o.get("type") != "vless":
            continue
        tls = o.setdefault("tls", {})
        if tls.get("enabled") and "fragment" not in tls:
            tls["fragment"] = True
            tls["fragment_fallback_delay"] = "500ms"
    return json.dumps(cfg, ensure_ascii=False, indent=2)


def inject_v2ray_json(text: str) -> str:
    try:
        cfg = json.loads(text)
    except Exception:
        return text
    tag = "fragment"
    has = any(
        o.get("tag") == tag
        or (
            o.get("protocol") == "freedom"
            and (o.get("settings") or {}).get("fragment")
        )
        for o in (cfg.get("outbounds") or [])
    )
    if not has:
        cfg.setdefault("outbounds", []).append(
            {
                "tag": tag,
                "protocol": "freedom",
                "settings": {
                    "fragment": {
                        "packets": "tlshello",
                        "length": "100-200",
                        "interval": "10-20",
                    }
                },
                "streamSettings": {"sockopt": {"TcpNoDelay": True}},
            }
        )
    for o in cfg.get("outbounds") or []:
        if o.get("protocol") in ("vless", "vmess", "trojan"):
            sock = o.setdefault("streamSettings", {}).setdefault("sockopt", {})
            sock.setdefault("dialerProxy", tag)
    return json.dumps(cfg, ensure_ascii=False, indent=2)


def transform(body: bytes, content_type: str) -> bytes:
    text = body.decode("utf-8", "replace")
    ct = (content_type or "").lower()
    if "application/json" in ct or text.lstrip().startswith("{"):
        if '"protocol"' in text:
            text = inject_v2ray_json(text)
        else:
            text = inject_singbox(text)
    elif "yaml" in ct or text.lstrip().startswith("mode:") or "proxies:" in text[:200]:
        text = inject_clash(text)
    else:
        text = inject_base64_links(text)
    return text.encode("utf-8")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args) -> None:
        return

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/healthz":
            data = b"ok"
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        if not parsed.path.startswith("/sub/"):
            self.send_error(404)
            return

        url = UPSTREAM + parsed.path + (("?" + parsed.query) if parsed.query else "")
        headers = {}
        for h in ("User-Agent", "Accept", "Accept-Language"):
            v = self.headers.get(h)
            if v:
                headers[h] = v
        try:
            with urlopen(Request(url, headers=headers), timeout=30) as resp:
                body = resp.read()
                ctype = resp.headers.get("Content-Type", "text/plain; charset=utf-8")
                pass_headers = {}
                for h in (
                    "profile-update-interval",
                    "subscription-userinfo",
                    "profile-title",
                    "support-url",
                    "profile-web-page-url",
                    "content-disposition",
                ):
                    if resp.headers.get(h):
                        pass_headers[h] = resp.headers.get(h)
                try:
                    new_body = transform(body, ctype)
                except Exception:
                    new_body = body
        except Exception as e:
            msg = str(e).encode()
            self.send_response(502)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(msg)))
            self.end_headers()
            self.wfile.write(msg)
            return

        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(new_body)))
        for k, v in pass_headers.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(new_body)


def main() -> None:
    httpd = ThreadingHTTPServer(LISTEN, Handler)
    httpd.serve_forever()


if __name__ == "__main__":
    main()
