"""شبیه‌سازی کامل ثبت منبع ورود کاربر (لینک کمپین / دعوت / مستقیم / هدیه).

آپدیت‌های واقعی telegram.Update از زنجیرهٔ واقعی هندلرها (گروه -2 ثبت منبع، گروه -1 قفل تعمیر،
/start اصلی) با دیتابیس SQLite واقعی رد می‌شوند؛ فقط لایهٔ HTTP تلگرام قلابی است.
"""
from __future__ import annotations

import inspect
import json
import sqlite3
import sys
import time
from pathlib import Path

BOT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BOT_ROOT))

import pytest  # noqa: E402
import pytest_asyncio  # noqa: E402
from telegram import Update  # noqa: E402
from telegram.ext import Application, CommandHandler, MessageHandler, TypeHandler, filters  # noqa: E402
from telegram.request import BaseRequest  # noqa: E402

from database import Database  # noqa: E402
from handlers.attribution import capture_start_source  # noqa: E402
from handlers.gates import maintenance_gate  # noqa: E402
from handlers.start import start  # noqa: E402
from utils.attribution import classify_start_payload, extract_start_payload  # noqa: E402

BOT_USERNAME = "FalconVPNs_bot"
NEW_USER = 7_100_000_001
OTHER_USER = 7_100_000_002
INVITER = 7_100_000_099


class FakeTelegram(BaseRequest):
    """جای HTTP تلگرام: درخواست‌ها را ثبت و پاسخ معتبر برمی‌گرداند."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []
        self.member_status = "member"
        self._mid = 1000

    async def initialize(self) -> None:
        return None

    async def shutdown(self) -> None:
        return None

    async def do_request(self, url, method, request_data=None, **kwargs):
        endpoint = url.rsplit("/", 1)[-1]
        params = dict(request_data.parameters) if request_data else {}
        self.calls.append((endpoint, params))
        if endpoint == "getMe":
            result = {"id": 1, "is_bot": True, "first_name": "Falcon", "username": BOT_USERNAME}
        elif endpoint == "getChatMember":
            result = {
                "status": self.member_status,
                "user": {"id": int(params.get("user_id", 0)), "is_bot": False, "first_name": "u"},
            }
        elif endpoint in {"sendMessage", "sendPhoto"}:
            self._mid += 1
            chat_id = int(params.get("chat_id", 0))
            result = {
                "message_id": self._mid,
                "date": int(time.time()),
                "chat": {"id": chat_id, "type": "private"},
                "text": str(params.get("text", "")),
            }
        else:
            result = True
        return 200, json.dumps({"ok": True, "result": result}).encode()

    def texts_to(self, chat_id: int) -> list[str]:
        return [
            str(p.get("text", ""))
            for e, p in self.calls
            if e == "sendMessage" and int(p.get("chat_id", 0)) == chat_id
        ]


@pytest_asyncio.fixture
async def env(tmp_path):
    transport = FakeTelegram()
    app = Application.builder().token("123:TEST").request(transport).get_updates_request(FakeTelegram()).build()
    # همان ترتیب main.py
    app.add_handler(TypeHandler(Update, capture_start_source), group=-2)
    app.add_handler(TypeHandler(Update, maintenance_gate), group=-1)
    app.add_handler(CommandHandler("start", start))
    plain_text: list[str] = []

    async def on_text(update, context):
        plain_text.append(update.message.text)

    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    db = Database(tmp_path / "bot.db")
    await db.connect()
    app.bot_data["db"] = db
    await app.initialize()
    seq = {"n": 0}

    async def send(user_id: int, text: str, chat_type: str = "private", first_name: str = "Ali"):
        seq["n"] += 1
        msg = {
            "message_id": seq["n"],
            "date": int(time.time()),
            "chat": {"id": user_id if chat_type == "private" else -100500, "type": chat_type},
            "from": {"id": user_id, "is_bot": False, "first_name": first_name},
            "text": text,
        }
        if text.startswith("/"):
            msg["entities"] = [{"type": "bot_command", "offset": 0, "length": len(text.split()[0])}]
        update = Update.de_json({"update_id": seq["n"], "message": msg}, app.bot)
        await app.process_update(update)

    yield {"app": app, "db": db, "tg": transport, "send": send, "plain_text": plain_text, "path": tmp_path / "bot.db"}
    await app.shutdown()
    await db.close()


def rows(path: Path, sql: str, params: tuple = ()) -> list[tuple]:
    conn = sqlite3.connect(path)
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


def acquisition(path: Path, user_id: int):
    found = rows(
        path,
        "SELECT source_kind, campaign_code, referrer_id, start_payload FROM user_acquisition WHERE user_id=?",
        (user_id,),
    )
    return found[0] if found else None


def events(path: Path, user_id: int) -> list[tuple]:
    return rows(
        path,
        "SELECT source_kind, campaign_code, is_new_user FROM start_events WHERE user_id=? ORDER BY id",
        (user_id,),
    )


# ───────────────────────── طبقه‌بندی پارامتر ─────────────────────────


@pytest.mark.parametrize(
    "payload,kind,code,referrer",
    [
        (None, "direct", None, None),
        ("", "direct", None, None),
        ("   ", "direct", None, None),
        ("src_insta_story", "campaign", "insta_story", None),
        ("src-google", "campaign", "google", None),
        ("SRC_Google_Ads", "campaign", "google_ads", None),
        ("instagram", "campaign", "instagram", None),
        ("tg-channel-1", "campaign", "tg-channel-1", None),
        ("ref_123456789", "referral", None, 123456789),
        ("ref-123456789", "referral", None, 123456789),
        ("REF123456789", "referral", None, 123456789),
        ("123456789", "referral", None, 123456789),
        ("gift5_abcDEF123", "gift", None, None),
        ("1234", "other", None, None),
        ("src_", "other", None, None),
        ("src-", "other", None, None),
        ("src_9abc", "other", None, None),
        ("src", "campaign", "src", None),
        ("_hack", "other", None, None),
        ("bad$payload", "other", None, None),
    ],
)
def test_classify_payload(payload, kind, code, referrer):
    result = classify_start_payload(payload, NEW_USER)
    assert result["kind"] == kind
    assert result["code"] == code
    assert result["referrer_id"] == referrer


def test_self_referral_counts_as_direct_but_keeps_payload():
    result = classify_start_payload(f"ref_{NEW_USER}", NEW_USER)
    assert result["kind"] == "direct"
    assert result["payload"] == f"ref_{NEW_USER}"


def test_payload_is_capped_to_telegram_limit():
    result = classify_start_payload("src_" + "a" * 200, NEW_USER)
    assert len(result["payload"]) == 64
    assert result["kind"] == "campaign"
    assert result["code"] == "a" * 60


@pytest.mark.parametrize(
    "text,expected",
    [
        ("/start", ""),
        ("/start src_google", "src_google"),
        ("/start@FalconVPNs_bot src_google", "src_google"),
        ("/START  ref_123456  ", "ref_123456"),
        ("/startx", None),
        ("/buy", None),
        ("سلام", None),
        ("", None),
        (None, None),
    ],
)
def test_extract_payload(text, expected):
    assert extract_start_payload(text) == expected


def test_referral_regex_matches_start_handler():
    from handlers.start import _parse_referrer

    for raw in ["ref_123456789", "123456789", "REF-55555", "ref_1234", "src_x", "gift5_a"]:
        parsed = _parse_referrer([raw])
        cls = classify_start_payload(raw, NEW_USER)
        assert (cls["kind"] == "referral") == (parsed is not None), raw
        if parsed is not None:
            assert cls["referrer_id"] == parsed


def test_main_registers_capture_before_maintenance_gate():
    import main

    source = inspect.getsource(main.main)
    capture = source.index("TypeHandler(Update, capture_start_source), group=-2")
    gate = source.index("TypeHandler(Update, maintenance_gate), group=-1")
    assert capture < gate


# ───────────────────────── سناریوهای واقعی ─────────────────────────


@pytest.mark.asyncio
async def test_new_user_from_campaign_link(env):
    await env["send"](NEW_USER, "/start src_insta_story")
    assert acquisition(env["path"], NEW_USER) == ("campaign", "insta_story", None, "src_insta_story")
    assert events(env["path"], NEW_USER) == [("campaign", "insta_story", 1)]
    assert await env["db"].get_user(NEW_USER) is not None, "ثبت‌نام عادی باید انجام شود"
    texts = env["tg"].texts_to(NEW_USER)
    assert any("Falcon VPN" in t for t in texts), "پیام خوش‌آمد باید ارسال شود"


@pytest.mark.asyncio
async def test_new_user_plain_start_is_direct(env):
    await env["send"](NEW_USER, "/start")
    assert acquisition(env["path"], NEW_USER) == ("direct", None, None, None)
    assert events(env["path"], NEW_USER) == [("direct", None, 1)]


@pytest.mark.asyncio
async def test_bot_mention_form_of_start(env):
    await env["send"](NEW_USER, f"/start@{BOT_USERNAME} src_google")
    assert acquisition(env["path"], NEW_USER)[:2] == ("campaign", "google")


@pytest.mark.asyncio
async def test_referral_link_keeps_invite_reward_working(env):
    await env["send"](INVITER, "/start")
    before = await env["db"].get_trial_credit(INVITER)
    await env["send"](NEW_USER, f"/start ref_{INVITER}")

    assert acquisition(env["path"], NEW_USER) == ("referral", None, INVITER, f"ref_{INVITER}")
    user = await env["db"].get_user(NEW_USER)
    assert int(user["referred_by"]) == INVITER, "منطق قبلی معرف نباید خراب شود"
    assert await env["db"].get_trial_credit(INVITER) == before + 1, "پاداش دعوت‌کننده باید داده شود"
    assert any("لینک دعوت" in t for t in env["tg"].texts_to(INVITER)), "دعوت‌کننده باید خبردار شود"


@pytest.mark.asyncio
async def test_self_referral_new_user(env):
    await env["send"](NEW_USER, f"/start ref_{NEW_USER}")
    assert acquisition(env["path"], NEW_USER)[0] == "direct"
    user = await env["db"].get_user(NEW_USER)
    assert not user.get("referred_by")


@pytest.mark.asyncio
async def test_existing_user_clicking_campaign_is_not_reattributed(env):
    await env["send"](NEW_USER, "/start")
    await env["send"](NEW_USER, "/start src_telegram_ads")
    assert acquisition(env["path"], NEW_USER)[0] == "direct", "منبع اولین ورود حفظ شود"
    assert events(env["path"], NEW_USER) == [("direct", None, 1), ("campaign", "telegram_ads", 0)]


@pytest.mark.asyncio
async def test_first_touch_wins_between_two_campaigns(env):
    await env["send"](NEW_USER, "/start src_google")
    await env["send"](NEW_USER, "/start src_instagram")
    assert acquisition(env["path"], NEW_USER)[1] == "google"
    assert events(env["path"], NEW_USER) == [("campaign", "google", 1), ("campaign", "instagram", 0)]


@pytest.mark.asyncio
async def test_existing_user_plain_start_logs_nothing(env):
    await env["send"](NEW_USER, "/start src_google")
    await env["send"](NEW_USER, "/start")
    await env["send"](NEW_USER, "/start")
    assert len(events(env["path"], NEW_USER)) == 1


@pytest.mark.asyncio
async def test_legacy_user_has_no_acquisition_row(env):
    # کاربری که قبل از این قابلیت ثبت شده
    await env["db"].create_user(OTHER_USER, "old", "Old")
    await env["send"](OTHER_USER, "/start src_google")
    assert acquisition(env["path"], OTHER_USER) is None
    assert events(env["path"], OTHER_USER) == [("campaign", "google", 0)]


@pytest.mark.asyncio
async def test_gift_link_for_existing_user(env):
    await env["send"](NEW_USER, "/start")
    await env["send"](NEW_USER, "/start gift5_nonexistent")
    assert acquisition(env["path"], NEW_USER)[0] == "direct"
    assert events(env["path"], NEW_USER)[-1] == ("gift", None, 0)
    assert any("لینک هدیه" in t for t in env["tg"].texts_to(NEW_USER)), "مسیر هدیه باید مثل قبل جواب دهد"


@pytest.mark.asyncio
async def test_campaign_captured_during_maintenance(env):
    await env["db"].set_setting("maintenance_mode", "1")
    await env["send"](NEW_USER, "/start src_youtube")
    assert acquisition(env["path"], NEW_USER)[:2] == ("campaign", "youtube")
    assert await env["db"].get_user(NEW_USER) is None, "در حالت تعمیر /start اجرا نمی‌شود"
    assert any("به‌روزرسانی" in t or "تعمیر" in t for t in env["tg"].texts_to(NEW_USER))

    await env["db"].set_setting("maintenance_mode", "0")
    await env["send"](NEW_USER, "/start")
    assert acquisition(env["path"], NEW_USER)[:2] == ("campaign", "youtube"), "منبع اول بعد از تعمیر هم حفظ شود"
    assert await env["db"].get_user(NEW_USER) is not None


@pytest.mark.asyncio
async def test_not_channel_member_still_attributed(env):
    env["tg"].member_status = "left"
    await env["send"](NEW_USER, "/start src_sms")
    assert acquisition(env["path"], NEW_USER)[:2] == ("campaign", "sms")
    assert any("عضو" in t for t in env["tg"].texts_to(NEW_USER)), "پیام عضویت کانال باید بیاید"


@pytest.mark.asyncio
async def test_group_chat_start_is_ignored(env):
    await env["send"](NEW_USER, "/start src_google", chat_type="group")
    assert acquisition(env["path"], NEW_USER) is None
    assert events(env["path"], NEW_USER) == []


@pytest.mark.asyncio
async def test_other_messages_are_not_tracked(env):
    await env["send"](NEW_USER, "/start")
    await env["send"](NEW_USER, "سلام")
    await env["send"](NEW_USER, "/buy src_google")
    assert len(events(env["path"], NEW_USER)) == 1
    assert env["plain_text"] == ["سلام"], "پیام‌های معمولی باید به هندلر خودشان برسند"


@pytest.mark.asyncio
async def test_uppercase_code_is_normalized(env):
    await env["send"](NEW_USER, "/start SRC_Insta_Story")
    assert acquisition(env["path"], NEW_USER)[1] == "insta_story"


@pytest.mark.asyncio
async def test_invalid_payload_recorded_as_other(env):
    await env["send"](NEW_USER, "/start 12")
    assert acquisition(env["path"], NEW_USER)[:2] == ("other", None)


@pytest.mark.asyncio
async def test_db_failure_never_breaks_start(env, monkeypatch):
    async def boom(*args, **kwargs):
        raise RuntimeError("disk I/O error")

    monkeypatch.setattr(env["db"], "record_start_source", boom)
    await env["send"](NEW_USER, "/start src_google")
    assert await env["db"].get_user(NEW_USER) is not None
    assert any("Falcon VPN" in t for t in env["tg"].texts_to(NEW_USER))


@pytest.mark.asyncio
async def test_many_users_mixed_sources(env):
    plan = (
        [("src_google", "google")] * 5
        + [("src_instagram", "instagram")] * 3
        + [("", None)] * 4
        + [(f"ref_{INVITER}", None)] * 2
    )
    await env["send"](INVITER, "/start")
    for i, (payload, _code) in enumerate(plan):
        await env["send"](8_000_000_000 + i, f"/start {payload}".strip())
    counts = dict(
        rows(
            env["path"],
            "SELECT COALESCE(campaign_code, source_kind), COUNT(*) FROM user_acquisition "
            "WHERE user_id >= 8000000000 GROUP BY 1",
        )
    )
    assert counts == {"google": 5, "instagram": 3, "direct": 4, "referral": 2}
    assert await env["db"].get_trial_credit(INVITER) == 2


# ───────────────────────── اسکیما روی دیتابیس قدیمی ─────────────────────────


@pytest.mark.asyncio
async def test_schema_upgrade_keeps_existing_data(tmp_path):
    path = tmp_path / "legacy.db"
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE users (user_id INTEGER PRIMARY KEY, username TEXT, first_name TEXT,
            marzban_username TEXT, created_at TEXT, is_admin INTEGER DEFAULT 0, is_banned INTEGER DEFAULT 0);
        INSERT INTO users (user_id, username, first_name, marzban_username, created_at)
            VALUES (111111, 'old', 'Old', 'falcon_cfg_1', '2026-01-01 10:00:00');
        """
    )
    conn.commit()
    conn.close()

    for _ in range(2):  # دوبار بالا آمدن نباید خطا بدهد
        db = Database(path)
        await db.connect()
        await db.close()

    assert rows(path, "SELECT user_id, marzban_username FROM users") == [(111111, "falcon_cfg_1")]
    tables = {r[0] for r in rows(path, "SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"user_acquisition", "start_events"} <= tables
    assert rows(path, "SELECT COUNT(*) FROM user_acquisition") == [(0,)]
