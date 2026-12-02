"""شبیه‌ساز تلگرام برای تست دستی/ویدیویی ربات Falcon VPN.

هندلرهای واقعی ربات را با دیتابیس واقعی (کپی تازه) و Marzban قلابی
(http://127.0.0.1:8099) اجرا می‌کند و گفتگو را در یک رابط وب RTL نشان می‌دهد.

اجرا: python scripts/sim/server.py  [--port 8765]
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import shutil
import sys
import threading
import uuid
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[2]
BOT_DIR = ROOT / "falconvpn_bot"
SIM_DIR = Path(__file__).resolve().parent
STATE_DIR = SIM_DIR / "state"
MEDIA_DIR = SIM_DIR / "media"
SIM_DB = STATE_DIR / "bot_sim.db"
SEED_DB = STATE_DIR / "seed.db"
ORIGIN_DB = ROOT / "data" / "bot.db"

STATE_DIR.mkdir(parents=True, exist_ok=True)
MEDIA_DIR.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(BOT_DIR))

# config.py با override=True فایل .env واقعی را بار می‌کند؛ برای شبیه‌ساز
# ادمین‌های تست را بعد از ایمپورت اجباری می‌کنیم.
try:
    import config as _sim_config

    _sim_config.ADMIN_IDS = [999000111, 999000222]
    _sim_config.NOTIFY_IDS = [999000111, 999000222]
except Exception:  # pragma: no cover - فقط برای شبیه‌ساز
    pass

os.environ.setdefault("BOT_TOKEN", "123456:simulator-token")
os.environ.setdefault("BOT_USERNAME", "FalconVPNs_bot")
os.environ.setdefault("CHANNEL_USERNAME", "")
os.environ.setdefault("ADMIN_IDS", "999000111,999000222")
os.environ.setdefault("NOTIFY_IDS", "999000111,999000222")
os.environ.setdefault("MARZBAN_URL", "http://127.0.0.1:8099")
os.environ.setdefault("MARZBAN_USERNAME", "ashkan")
os.environ.setdefault("MARZBAN_PASSWORD", "demo")
os.environ.setdefault("DB_PATH", str(SIM_DB))
os.environ.setdefault("PUBLIC_GUIDE_BASE", "http://127.0.0.1:8010")
os.environ.setdefault("GUIDE_SECRET", "falcon-guide-dev-secret")
os.environ.setdefault("SUPPORT_USERNAME", "@FalconVPN_Support")

from telegram import (  # noqa: E402
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
)

from database import Database  # noqa: E402
from marzban_api import MarzbanAPI  # noqa: E402

ADMIN_ID = 999000111
LOOP: asyncio.AbstractEventLoop | None = None

import logging  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(SIM_DIR / "sim.log", encoding="utf-8"),
    ],
    force=True,
)
logger = logging.getLogger("sim")

# ───────────────────────────── وضعیت گفتگو ─────────────────────────────


class Conversation:
    def __init__(self) -> None:
        self.events: list[dict] = []
        self.menu: list[list[str]] = []
        self.commands: list[dict] = []
        self.user_id = 704512309
        self.username = "ashkan_m"
        self.first_name = "اشکان"
        self.counter = 0
        self.lock = threading.Lock()

    def reset(self) -> None:
        self.events.clear()
        self.menu = []
        self.counter = 0

    def add(self, event: dict) -> None:
        self.counter += 1
        event["id"] = self.counter
        event["at"] = datetime.now().strftime("%H:%M:%S")
        with self.lock:
            self.events.append(event)


CONV = Conversation()


def _markup_json(markup) -> dict | None:
    if markup is None:
        return None
    if isinstance(markup, InlineKeyboardMarkup):
        rows = []
        for row in markup.inline_keyboard:
            cells = []
            for btn in row:
                cells.append(
                    {
                        "text": btn.text,
                        "callback_data": getattr(btn, "callback_data", None),
                        "url": getattr(btn, "url", None),
                    }
                )
            rows.append(cells)
        return {"type": "inline", "rows": rows}
    if isinstance(markup, ReplyKeyboardMarkup):
        rows = [[btn.text for btn in row] for row in markup.keyboard]
        CONV.menu = rows
        return {"type": "reply", "rows": rows}
    return None


# ───────────────────────────── اشیای قلابی تلگرام ─────────────────────────────


class FakeUser:
    def __init__(self, user_id: int, username: str | None, first_name: str) -> None:
        self.id = user_id
        self.username = username
        self.first_name = first_name
        self.is_bot = False
        self.full_name = first_name


class FakeChat:
    def __init__(self, chat_id: int) -> None:
        self.id = chat_id
        self.type = "private"


class FakeFile:
    def __init__(self, payload: bytes) -> None:
        self.payload = payload

    async def download_to_drive(self, custom_path: str) -> None:
        Path(custom_path).write_bytes(self.payload)


class FakeMessage:
    def __init__(self, chat_id: int, text: str = "") -> None:
        self.chat_id = chat_id
        self.text = text
        self.caption = None
        self.photo = []
        self.message_id = 1
        self.chat = FakeChat(chat_id)

    async def reply_text(self, text, **kwargs):
        CONV.add(
            {
                "kind": "text",
                "from": "bot",
                "text": text,
                "markup": _markup_json(kwargs.get("reply_markup")),
            }
        )
        return FakeMessage(self.chat_id, text)

    async def reply_photo(self, photo=None, caption=None, **kwargs):
        name = f"qr-{uuid.uuid4().hex[:8]}.png"
        data = photo if isinstance(photo, (bytes, bytearray)) else getattr(photo, "input_file_content", b"")
        try:
            (MEDIA_DIR / name).write_bytes(bytes(data))
        except Exception:
            name = ""
        CONV.add(
            {
                "kind": "photo",
                "from": "bot",
                "text": caption or "",
                "photo": f"/media/{name}" if name else "",
                "markup": _markup_json(kwargs.get("reply_markup")),
            }
        )
        return FakeMessage(self.chat_id, caption or "")

    async def edit_text(self, text, **kwargs):
        CONV.add(
            {
                "kind": "text",
                "from": "bot",
                "text": text,
                "markup": _markup_json(kwargs.get("reply_markup")),
                "edited": True,
            }
        )
        return FakeMessage(self.chat_id, text)


class FakeChatMember:
    status = "member"
    is_member = True


class FakeBot:
    def __init__(self, user: FakeUser) -> None:
        self.user = user

    async def send_message(self, chat_id, text, **kwargs):
        CONV.add(
            {
                "kind": "text",
                "from": "bot",
                "text": text,
                "markup": _markup_json(kwargs.get("reply_markup")),
                "to": chat_id,
            }
        )
        return FakeMessage(int(chat_id), text)

    async def send_photo(self, chat_id, photo=None, caption=None, **kwargs):
        name = f"qr-{uuid.uuid4().hex[:8]}.png"
        data = getattr(photo, "input_file_content", b"")
        try:
            (MEDIA_DIR / name).write_bytes(bytes(data))
        except Exception:
            name = ""
        CONV.add(
            {
                "kind": "photo",
                "from": "bot",
                "text": caption or "",
                "photo": f"/media/{name}" if name else "",
                "to": chat_id,
            }
        )
        return FakeMessage(int(chat_id), caption or "")

    async def get_chat_member(self, chat_id, user_id):
        return FakeChatMember()

    async def get_file(self, file_id):
        return FakeFile(b"\xff\xd8\xff\xe0fake-jpeg")

    async def forward_message(self, chat_id, from_chat_id, message_id):
        CONV.add({"kind": "text", "from": "bot", "text": "↪️ رسید فوروارد شد", "to": chat_id})
        return FakeMessage(int(chat_id), "")

    async def delete_webhook(self, **kwargs):
        return True

    async def set_my_commands(self, commands, **kwargs):
        CONV.commands = [
            {"command": getattr(c, "command", ""), "description": getattr(c, "description", "")}
            for c in commands
        ]
        return True

    async def get_my_commands(self, **kwargs):
        return list(getattr(CONV, "commands", []))

    async def get_me(self):
        return self.user


class FakeQuery:
    def __init__(self, data: str, message: FakeMessage, user: FakeUser) -> None:
        self.data = data
        self.message = message
        self.from_user = user
        self.id = str(uuid.uuid4())
        self.answers: list[str] = []

    async def answer(self, text: str = "", show_alert: bool = False, **kwargs):
        if text:
            CONV.add(
                {
                    "kind": "toast",
                    "from": "system",
                    "text": text,
                    "alert": bool(show_alert),
                }
            )
        return True

    async def edit_message_text(self, text, **kwargs):
        return await self.message.edit_text(text, **kwargs)


class FakeUpdate:
    def __init__(
        self,
        user: FakeUser,
        *,
        text: str | None = None,
        callback: str | None = None,
        args: list[str] | None = None,
    ) -> None:
        self.effective_user = user
        self.effective_chat = FakeChat(user.id)
        self.message = FakeMessage(user.id, text or "") if text is not None else None
        self.callback_query = (
            FakeQuery(callback, FakeMessage(user.id), user) if callback else None
        )
        self.update_id = int(uuid.uuid4().int % 10**9)
        self.effective_message = (
            self.message or (self.callback_query.message if self.callback_query else None)
        )


class FakeContext:
    def __init__(self, bot_data: dict, bot: FakeBot, args: list[str] | None = None) -> None:
        self.bot_data = bot_data
        self.bot = bot
        self.user_data: dict = {}
        self.chat_data: dict = {}
        self.args = args or []
        self.error = None


# ───────────────────────────── هسته اپلیکیشن ─────────────────────────────


class Sim:
    def __init__(self) -> None:
        self.db: Database | None = None
        self.marzban: MarzbanAPI | None = None
        self.bot_data: dict = {}
        self.context: FakeContext | None = None
        self.bot: FakeBot | None = None
        self.user = FakeUser(CONV.user_id, CONV.username, CONV.first_name)

    async def start(self) -> None:
        if not SIM_DB.exists():
            shutil.copy2(SEED_DB if SEED_DB.exists() else ORIGIN_DB, SIM_DB)
        self.db = Database(str(SIM_DB))
        await self.db.connect()
        self.marzban = MarzbanAPI("http://127.0.0.1:8099", "ashkan", "demo")
        await self.marzban.login()
        self.bot_data = {"db": self.db, "marzban": self.marzban}
        await self._point_servers_to_fake()
        self.bot = FakeBot(FakeUser(1, "FalconVPNs_bot", "Falcon VPN"))
        self.context = FakeContext(self.bot_data, self.bot)
        try:
            from main import register_bot_commands

            await register_bot_commands(self.bot)
        except Exception:
            pass

    async def reset(self, *, keep_user: bool = True) -> None:
        CONV.reset()
        # پاک‌سازی داده‌ها با SQL (فایل DB باز است و پنل Django هم به آن وصل است)
        for table in (
            "wallet_transactions",
            "referral_rewards",
            "panel_invoice",
            "payments",
            "orders",
            "panel_ticketmessage",
            "panel_ticket",
            "users",
        ):
            try:
                await self.db._execute(f"DELETE FROM {table}")
            except Exception:
                pass
        try:
            import urllib.request

            urllib.request.urlopen(
                urllib.request.Request("http://127.0.0.1:8099/control/reset", method="POST"),
                timeout=5,
            ).read()
        except Exception:
            pass
        self.bot_data["db"] = self.db
        self.context = FakeContext(self.bot_data, self.bot)
        if not keep_user:
            self.user = FakeUser(CONV.user_id, CONV.username, CONV.first_name)

    async def send_text(self, text: str) -> None:
        from main import handle_text

        user = self.user
        CONV.add({"kind": "text", "from": "user", "text": text})
        update = FakeUpdate(user, text=text)
        self.context.user_data = self.context.user_data or {}
        await handle_text(update, self.context)

    async def send_callback(self, data: str) -> None:
        from main import handle_text  # noqa: F401

        from handlers.admin import approve_order, reject_order
        from handlers.buy import buy_callback
        from handlers.dashboard import dashboard_callback
        from handlers.payments import payment_callback
        from handlers.services import services_callback
        from handlers.trial import trial_callback

        CONV.add({"kind": "click", "from": "user", "text": data})
        update = FakeUpdate(self.user, callback=data)
        prefix = data.split(":", 1)[0]
        handlers = {
            "buy": buy_callback,
            "svc": services_callback,
            "dash": dashboard_callback,
            "pay": payment_callback,
            "trial": trial_callback,
            "approve": approve_order,
            "reject": reject_order,
        }
        handler = handlers.get(prefix)
        if handler is None:
            CONV.add({"kind": "toast", "from": "system", "text": f"callback ناشناخته: {data}"})
            return
        await handler(update, self.context)

    async def command_start(self, args: list[str] | None = None) -> None:
        from handlers.start import start

        CONV.add({"kind": "text", "from": "user", "text": "/start" + (" " + " ".join(args or []))})
        self.context.args = args or []
        update = FakeUpdate(self.user, text="/start")
        await start(update, self.context)

    async def invite(self, new_id: int, name: str) -> None:
        """کاربر تازه با لینک دعوت وارد می‌شود (ref_<id>)."""
        from handlers.start import start

        inviter_id = self.user.id
        invited = FakeUser(new_id, f"friend{new_id % 1000}", name)
        CONV.add(
            {
                "kind": "text",
                "from": "user",
                "text": f"/start ref_{inviter_id}  ← کاربر تازه ({new_id})",
            }
        )
        ctx = FakeContext(self.bot_data, self.bot, args=[f"ref_{inviter_id}"])
        update = FakeUpdate(invited, text="/start")
        await start(update, ctx)
        await self.db.create_user(new_id, invited.username, name)

    async def _point_servers_to_fake(self) -> None:
        """در دیتابیس شبیه‌ساز، سرورها را به Marzban قلابی وصل می‌کند."""
        try:
            await self.db._execute(
                "UPDATE panel_vpnserver SET api_url = ?, username = ?, password = ?",
                ("http://127.0.0.1:8099", "ashkan", "demo"),
            )
        except Exception:
            pass

    def state(self) -> dict:
        return {
            "events": CONV.events,
            "menu": CONV.menu,
            "commands": getattr(CONV, "commands", []),
            "user": {
                "id": self.user.id,
                "username": self.user.username,
                "first_name": self.user.first_name,
            },
        }


SIM = Sim()


# ───────────────────────────── HTTP ─────────────────────────────


class Handler(BaseHTTPRequestHandler):
    server_version = "FalconSim/1.0"

    def log_message(self, fmt, *args):
        pass

    def _json(self, payload, status: int = 200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _bytes(self, payload: bytes, ctype: str):
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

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
        path = parsed.path
        if path in {"/", "/index.html"}:
            return self._bytes((SIM_DIR / "index.html").read_bytes(), "text/html; charset=utf-8")
        if path == "/api/state":
            return self._json(SIM.state())
        if path.startswith("/media/"):
            file = MEDIA_DIR / path[len("/media/") :]
            if file.exists():
                return self._bytes(file.read_bytes(), "image/png")
            return self._json({"detail": "not found"}, 404)
        if path.startswith("/videos/"):
            file = ROOT / "docs" / "videos" / path[len("/videos/") :]
            if file.exists() and file.suffix == ".webm":
                return self._bytes(file.read_bytes(), "video/webm")
            return self._json({"detail": "not found"}, 404)
        if path == "/api/db":
            query = parse_qs(parsed.query)
            return self._json(self._db_info(query))
        return self._json({"detail": "not found"}, 404)

    def _db_info(self, query) -> dict:
        what = (query.get("what") or ["summary"])[0]
        db = SIM.db
        if not db:
            return {}
        return LOOP.run_until_complete(self._db_info_async(what))

    async def _db_info_async(self, what: str) -> dict:
        db = SIM.db
        if what == "orders":
            rows = await db._fetchall(
                "SELECT id,user_id,plan_name,amount,status,payment_method,"
                "quantity,unit_price,kind FROM orders ORDER BY id DESC LIMIT 10"
            )
            return {"orders": rows}
        if what == "wallet":
            rows = await db._fetchall(
                "SELECT id,user_id,amount,kind,description,created_at "
                "FROM wallet_transactions ORDER BY id DESC LIMIT 10"
            )
            return {"wallet": rows}
        return {}

    def do_POST(self):  # noqa: N802
        with open(SIM_DIR / "trace.log", "a", encoding="utf-8") as fh:
            fh.write(f"enter {self.path} len={self.headers.get('Content-Length')}\n")
        try:
            self._handle_post()
        except Exception as exc:  # noqa: BLE001
            import traceback

            with open(SIM_DIR / "error.log", "a", encoding="utf-8") as fh:
                fh.write(f"\n=== {datetime.now()} {self.path} ===\n")
                fh.write(traceback.format_exc())
            try:
                self._json({"ok": False, "error": f"{type(exc).__name__}: {exc}"}, 500)
            except Exception:
                pass
        with open(SIM_DIR / "trace.log", "a", encoding="utf-8") as fh:
            fh.write(f"exit {self.path}\n")

    def _handle_post(self):
        parsed = urlparse(self.path)
        path = parsed.path
        body = self._body()
        payload = self._post(path, body)
        if payload is None:
            return self._json({"detail": "not found"}, 404)
        return self._json(payload)

    def _post(self, path: str, body: dict):
        if path == "/api/send":
            text = str(body.get("text") or "").strip()
            if text:
                LOOP.run_until_complete(SIM.send_text(text))
            return SIM.state()
        if path == "/api/callback":
            data = str(body.get("data") or "").strip()
            if data:
                LOOP.run_until_complete(SIM.send_callback(data))
            return SIM.state()
        if path == "/api/start":
            LOOP.run_until_complete(SIM.command_start(body.get("args") or []))
            return SIM.state()
        if path == "/api/invite":
            new_id = int(body.get("user_id") or 704512999)
            LOOP.run_until_complete(SIM.invite(new_id, str(body.get("name") or "دوست")))
            return SIM.state()
        if path == "/api/reset":
            LOOP.run_until_complete(SIM.reset())
            return {"ok": True}
        if path == "/api/user":
            CONV.user_id = int(body.get("id") or CONV.user_id)
            CONV.username = body.get("username") or CONV.username
            CONV.first_name = body.get("first_name") or CONV.first_name
            SIM.user = FakeUser(CONV.user_id, CONV.username, CONV.first_name)
            return {"ok": True}
        if path == "/api/create_order":
            order_id = LOOP.run_until_complete(
                SIM.db.create_order(
                    int(body.get("user_id") or CONV.user_id),
                    str(body.get("plan_name") or "plan_5g"),
                    int(body.get("amount") or 45000),
                    str(body.get("payment_method") or "card"),
                    config_name=body.get("config_name"),
                    quantity=int(body.get("quantity") or 1),
                    unit_price=int(body.get("unit_price") or body.get("amount") or 45000),
                    kind=str(body.get("kind") or "service"),
                )
            )
            if body.get("status"):
                LOOP.run_until_complete(
                    SIM.db.update_order_status(order_id, str(body["status"]))
                )
            return {"ok": True, "order_id": order_id}
        if path == "/api/activate":
            from handlers.shop import activate_subscription

            ok = LOOP.run_until_complete(
                activate_subscription(
                    SIM.context,
                    int(body.get("user_id") or CONV.user_id),
                    int(body["order_id"]),
                )
            )
            return {"ok": bool(ok)}
        if path == "/api/userdata":
            SIM.context.user_data.update(body.get("data") or {})
            return {"ok": True, "user_data": dict(SIM.context.user_data)}
        if path == "/api/wallet":
            user_id = int(body.get("user_id") or CONV.user_id)
            LOOP.run_until_complete(
                SIM.db.add_wallet(
                    user_id,
                    int(body.get("delta") or 0),
                    kind=str(body.get("kind") or "topup"),
                    description=str(body.get("description") or ""),
                )
            )
            return {"ok": True}
        return None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()

    global LOOP
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    LOOP = loop
    loop.run_until_complete(SIM.start())

    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"sim http://127.0.0.1:{args.port}", flush=True)
    httpd.serve_forever()


if __name__ == "__main__":
    main()
