"""سناریوهای واقعی راند پنجم — تست با دادهٔ ساختگی (بدون شبکه/تلگرام واقعی).

پوشش:
- سیاست نام کانفیگ برای تعداد > ۱ (نام پایه → base,base2,... یا N نام جدا)
- نام تصادفی همیشه معتبر
- ارسال QR و لینک جداگانه برای هر کانفیگ سفارش چندتایی
- سفارش «افزایش حجم» (volume_topup) روی کانفیگ منقضی
- قیمت‌گذاری حجمی ۳٬۰۰۰ تومان/گیگ
- دکمه کپی لینک دعوت (copy_text) و مخفی‌سازی دکمه راهنما
- درست بودن ایزولهٔ RTL برای تاریخ/آیدی

اجرا:  BOT_TOKEN=test pytest tests/test_round5_scenarios.py -v
"""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from types import SimpleNamespace

BOT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BOT_ROOT))

import pytest  # noqa: E402

from handlers.buy import _parse_config_names, _first_taken_config_name  # noqa: E402
from handlers.shop import activate_subscription, activate_volume_topup  # noqa: E402
from utils.helpers import (  # noqa: E402
    LRI,
    PDI,
    RLM,
    random_config_name,
    rtl,
    sanitize_config_name,
    to_shamsi,
)
from utils.keyboard import (  # noqa: E402
    service_detail_keyboard,
    trial_invite_keyboard,
    volume_topup_keyboard,
)
from utils.qrcode_png import make_config_qr_png  # noqa: E402

USER_ID = 380721617


# ───────────────────────── Fakeها ─────────────────────────


class FakeBot:
    def __init__(self) -> None:
        self.photos: list[dict] = []
        self.messages: list[dict] = []

    async def send_photo(self, **kwargs):
        self.photos.append(kwargs)

    async def send_message(self, **kwargs):
        self.messages.append(kwargs)


class FakeMessage:
    def __init__(self, text: str = ""):
        self.text = text
        self.replies: list[tuple[str, object]] = []

    async def reply_text(self, text, **kwargs):
        self.replies.append((text, kwargs))


class FakeMarzban:
    """MarzbanAPI قلابی: create_user/extend_user/get_user/search را شبیه‌سازی می‌کند."""

    def __init__(self, existing: set[str] | None = None) -> None:
        self.users: dict[str, dict] = {}
        self.existing = existing or set()
        self.created: list[str] = []
        self.extended: list[tuple[str, int]] = []
        self.renewed: list[str] = []

    async def get_user(self, username: str):
        if username in self.users:
            return self.users[username]
        if username in self.existing:
            return {"username": username, "status": "active", "links": []}
        return None

    async def create_user(self, username, gb, days, **kwargs):
        if username in self.existing or username in self.users:
            return None
        link = f"vless://uuid-{username}@1.2.3.4:443?security=reality#cfg"
        self.users[username] = {
            "username": username,
            "status": "active",
            "links": [link],
            "used_traffic": 0,
            "data_limit": gb * 1024**3,
            "expire": 1893456000,
        }
        self.created.append(username)
        return self.users[username]

    async def create_fresh_user(self, user_id, gb, days, name=None, **kwargs):
        from utils.helpers import build_marzban_username, marzban_name_prefix

        base = "".join(ch for ch in (name or "").strip().lower() if ch.isalpha())
        budget = max(1, 32 - len(marzban_name_prefix(user_id)))
        # نام سفارشی (با برش تا ۳۲) سپس تصادفی
        candidates: list[str] = []
        if base:
            for attempt in range(8):
                if attempt == 0:
                    candidates.append(base[:budget])
                else:
                    num = str(attempt + 1)
                    candidates.append(f"{base[: max(1, budget - len(num))]}{num}")
        for _ in range(8):
            candidates.append("".join(__import__("secrets").choice("abcdefghijkm") for _ in range(min(4, budget))))
        for suffix in candidates:
            username = build_marzban_username(user_id, suffix)
            if len(username) > 32:
                continue
            result = await self.create_user(username, gb, days, **kwargs)
            if result:
                return username, result
        return None, None

    async def extend_user(self, username, add_gb=0, add_days=0):
        self.extended.append((username, add_gb))
        user = self.users.get(username)
        if user is None:
            user = {
                "username": username,
                "status": "expired",
                "links": [f"vless://uuid-{username}@1.2.3.4:443#cfg"],
                "used_traffic": 0,
                "data_limit": 10 * 1024**3,
                "expire": 1600000000,  # منقضی
            }
            self.users[username] = user
        user["data_limit"] = int(user.get("data_limit") or 0) + add_gb * 1024**3
        user["expire"] = 1893456000
        user["status"] = "active"
        return user

    async def renew_user(self, username, gb, days, **kwargs):
        self.renewed.append(username)
        user = await self.get_user(username)
        if not user:
            return None
        user["data_limit"] = gb * 1024**3
        return user

    async def users_for_telegram(self, user_id):
        prefix = f"falcon_{user_id}_"
        return [u for u in self.users.values() if u["username"].startswith(prefix)]

    async def close(self):
        pass


class FakeDB:
    def __init__(self, order: dict, plan: dict) -> None:
        self.order = order
        self.plan = plan
        self.orders_updated: list[tuple[int, str]] = []
        self.settings = {"guide_button_enabled": "0"}

    async def get_order(self, order_id):
        return dict(self.order) if int(self.order.get("id") or 0) == int(order_id) else None

    async def get_plan(self, plan_id):
        return dict(self.plan) if self.plan.get("id") == plan_id else None

    async def set_marzban_username(self, user_id, username):
        return True

    async def update_order_status(self, order_id, status):
        self.orders_updated.append((order_id, status))
        return True

    async def update_order_payments_status(self, order_id, status):
        return True

    async def apply_referral_reward(self, order_id):
        return None

    async def ensure_invoice(self, order_id):
        return "FV-000161"

    async def get_setting(self, key, default=""):
        return self.settings.get(key, default)

    async def get_settings(self, keys):
        return {k: self.settings.get(k, "") for k in keys}

    async def _fetchone(self, *a, **k):
        return None

    async def _fetchall(self, *a, **k):
        return []


def _ctx(bot, db, marzban):
    return SimpleNamespace(
        bot=bot,
        bot_data={"db": db, "marzban": marzban},
        user_data={},
    )


def _plan(**over):
    plan = {
        "id": "vol_20_1",
        "name": "۲۰ گیگابایت — ۱ ماهه",
        "category": "volume",
        "data_limit_gb": 20,
        "days": 30,
        "price": 60_000,
        "emoji": "🔥",
        "is_active": 1,
        "months": 1,
    }
    plan.update(over)
    return plan


def _order(**over):
    order = {
        "id": 161,
        "user_id": USER_ID,
        "plan_name": "vol_20_1",
        "amount": 120_000,
        "quantity": 2,
        "unit_price": 60_000,
        "config_name": "dsgfjdjgfdlgdfg",
        "config_names": None,
        "renew_username": None,
        "kind": "service",
        "extra_gb": 0,
        "server_id": None,
        "status": "pending",
    }
    order.update(over)
    return order


# ───────────────────── ۱) سیاست نام کانفیگ ─────────────────────


def test_parse_names_single_base_for_quantity_3():
    names, err = _parse_config_names("ashkan", 3)
    assert err is None
    assert names == ["ashkan"]


def test_parse_names_three_separate():
    names, err = _parse_config_names("ali, reza, sara", 3)
    assert err is None
    assert names == ["ali", "reza", "sara"]


def test_parse_names_three_separate_newlines():
    names, err = _parse_config_names("ali\nreza\nsara", 3)
    assert err is None
    assert names == ["ali", "reza", "sara"]


def test_parse_names_wrong_count_rejected():
    names, err = _parse_config_names("ali, reza", 3)
    assert names is None
    assert "دقیقاً" in err or "۳" in err


def test_parse_names_digits_and_underscore_allowed():
    names, err = _parse_config_names("ali123", 1)
    assert err is None
    assert names == ["ali123"]
    names, err = _parse_config_names("ashkan_01", 1)
    assert err is None
    assert names == ["ashkan_01"]


def test_parse_names_farsi_rejected():
    names, err = _parse_config_names("علی", 1)
    assert names is None


def test_parse_names_symbols_rejected():
    names, err = _parse_config_names("ali-reza", 1)
    assert names is None
    assert err
    names, err = _parse_config_names("ali@x", 1)
    assert names is None
    assert err


def test_parse_names_duplicate_rejected():
    names, err = _parse_config_names("ali, ali, reza", 3)
    assert names is None
    assert "متفاوت" in err


def test_random_name_always_sanitizes():
    for _ in range(200):
        name = random_config_name()
        assert sanitize_config_name(name) == name
        assert name.isalpha() and name.islower()


def test_long_config_name_truncated_for_telegram_id():
    """نام بلند با حروف/عدد/_ پذیرفته و تا سقف Marzban کوتاه می‌شود."""
    from utils.helpers import build_marzban_username, max_config_name_length, sanitize_config_name

    uid = 380721617
    max_len = max_config_name_length(uid)
    assert max_len <= 15
    long_name = "dajgfdsagfdgfdjkhgf5465465"  # فقط a-z و عدد، ولی خیلی بلند
    assert len(long_name) > max_len
    assert sanitize_config_name(long_name, max_len=max_len) == long_name[:max_len]
    names, err = _parse_config_names(long_name, 1, user_id=uid)
    assert err is None
    assert names == [long_name[:max_len]]
    # ساخت امن یوزرنیم حتی اگر نام بلند باشد
    username = build_marzban_username(uid, long_name)
    assert len(username) <= 32
    assert username.startswith(f"falcon_{uid}_")


def test_short_dual_names_accepted_for_telegram_id():
    names, err = _parse_config_names("ashkandddd\nashkanwww", 2, user_id=380721617)
    assert err is None
    assert names == ["ashkandddd", "ashkanwww"]


@pytest.mark.asyncio
async def test_taken_name_detects_suffix_collision():
    """اگر base2 قبلاً ساخته شده باشد، نام پایه single هم رد می‌شود."""
    ctx = _ctx(FakeBot(), FakeDB(_order(), _plan()), FakeMarzban(existing={f"falcon_{USER_ID}_ashkan2"}))
    ctx.user_data["quantity"] = 3
    taken = await _first_taken_config_name(ctx, USER_ID, ["ashkan"], expand_suffixes=True)
    assert taken == f"falcon_{USER_ID}_ashkan2"


@pytest.mark.asyncio
async def test_taken_name_none_when_free():
    ctx = _ctx(FakeBot(), FakeDB(_order(), _plan()), FakeMarzban())
    taken = await _first_taken_config_name(ctx, USER_ID, ["ashkan"], expand_suffixes=True)
    assert taken is None


# ───────────── ۲) فعال‌سازی سفارش چندتایی: QR جدا برای هر کانفیگ ─────────────


@pytest.mark.asyncio
async def test_activation_quantity_2_sends_separate_qr_per_config():
    """senarioo: خرید ۲ تا با نام پایه → دو کانفیگ + دو QR + پیام جدا برای هرکدام."""
    marzban = FakeMarzban()
    bot = FakeBot()
    db = FakeDB(_order(), _plan())
    ctx = _ctx(bot, db, marzban)

    ok = await activate_subscription(ctx, USER_ID, 161)
    assert ok is True

    # دو کانفیگ مجزا؛ نام پایه ممکن است برای سقف ۳۲ کاراکتر کوتاه شود
    assert len(marzban.created) == 2
    assert marzban.created[0].startswith(f"falcon_{USER_ID}_")
    assert marzban.created[1].startswith(f"falcon_{USER_ID}_")
    assert marzban.created[0] != marzban.created[1]
    assert all(len(u) <= 32 for u in marzban.created)

    # برای هر کانفیگ یک QR جداگانه
    assert len(bot.photos) == 2
    captions = [p["caption"] for p in bot.photos]
    assert any(marzban.created[0] in c for c in captions)
    assert any(marzban.created[1] in c for c in captions)

    # متن هر کانفیگ جداگانه + یک پیام جمع‌بندی
    texts = [m["text"] for m in bot.messages]
    assert any(marzban.created[1] in t for t in texts)
    assert any("سرویس‌های شما فعال شد" in t or "فعال شد" in t for t in texts)
    # هیچ پیامی هر دو لینک را یک‌جا نفرستاده
    assert not any(t.count("vless://") > 1 for t in texts)


@pytest.mark.asyncio
async def test_activation_quantity_3_explicit_names():
    """سه نام جداگانه → سه یوزرنیم دقیقاً همان نام‌ها."""
    marzban = FakeMarzban()
    bot = FakeBot()
    order = _order(
        quantity=3,
        amount=180_000,
        config_name=None,
        config_names=json.dumps(["ali", "reza", "sara"], ensure_ascii=False),
    )
    db = FakeDB(order, _plan())
    ctx = _ctx(bot, db, marzban)

    ok = await activate_subscription(ctx, USER_ID, 161)
    assert ok is True
    assert sorted(marzban.created) == sorted(
        [f"falcon_{USER_ID}_ali", f"falcon_{USER_ID}_reza", f"falcon_{USER_ID}_sara"]
    )
    assert len(bot.photos) == 3


@pytest.mark.asyncio
async def test_activation_long_second_name_still_creates_two():
    """باگ سفارش ۱۶۶: نام دوم خیلی بلند → قبلاً فقط یکی ساخته می‌شد؛ حالا هر دو."""
    marzban = FakeMarzban()
    bot = FakeBot()
    order = _order(
        id=166,
        quantity=2,
        amount=120_000,
        config_name="qwhwqewqewqe",
        config_names=json.dumps(
            ["qwhwqewqewqe", "uhjkdsfhgjkfhdkgdg"], ensure_ascii=False
        ),
    )
    db = FakeDB(order, _plan())
    ctx = _ctx(bot, db, marzban)

    ok = await activate_subscription(ctx, USER_ID, 166)
    assert ok is True
    assert len(marzban.created) == 2
    assert all(len(u) <= 32 for u in marzban.created)
    assert len(bot.photos) == 2


@pytest.mark.asyncio
async def test_activation_quantity_1_still_single_qr():
    """تعداد ۱ → دقیقاً یک QR و یک پیام فعال‌سازی."""
    marzban = FakeMarzban()
    bot = FakeBot()
    order = _order(quantity=1, amount=60_000, config_names=None)
    db = FakeDB(order, _plan())
    ctx = _ctx(bot, db, marzban)

    ok = await activate_subscription(ctx, USER_ID, 161)
    assert ok is True
    assert len(marzban.created) == 1
    assert len(bot.photos) == 1
    assert len(bot.messages) == 1
    assert "اشتراک شما فعال شد" in bot.messages[0]["text"]


@pytest.mark.asyncio
async def test_activation_auto_name_quantity_2():
    """بدون نام دلخواه (خودکار) → دو کانفیگ رندوم مجزا."""
    marzban = FakeMarzban()
    bot = FakeBot()
    order = _order(quantity=2, amount=120_000, config_name=None)
    db = FakeDB(order, _plan())
    ctx = _ctx(bot, db, marzban)

    ok = await activate_subscription(ctx, USER_ID, 161)
    assert ok is True
    assert len(marzban.created) == 2
    assert marzban.created[0] != marzban.created[1]
    assert len(bot.photos) == 2


# ───────────── ۳) افزایش حجم روی اشتراک منقضی ─────────────


@pytest.mark.asyncio
async def test_volume_topup_on_expired_config():
    """کاربر ۱۰ گیگی منقضی → ۳ گیگ اضافه؛ extend_user صدا زده و پیام موفق می‌رود."""
    username = f"falcon_{USER_ID}_oldplan"
    marzban = FakeMarzban()
    marzban.users[username] = {
        "username": username,
        "status": "expired",
        "links": [f"vless://uuid-{username}@5.6.7.8:443#cfg"],
        "used_traffic": 0,
        "data_limit": 10 * 1024**3,
        "expire": 1600000000,
    }
    bot = FakeBot()
    order = _order(
        id=200,
        plan_name="volume_topup",
        amount=9_000,
        quantity=1,
        kind="volume_topup",
        extra_gb=3,
        renew_username=username,
        config_name=None,
    )
    db = FakeDB(order, {})
    ctx = _ctx(bot, db, marzban)

    ok = await activate_subscription(ctx, USER_ID, 200)
    assert ok is True
    assert marzban.extended == [(username, 3)]
    # حجم کل: 10 + 3 = 13 گیگ و وضعیت فعال
    assert marzban.users[username]["data_limit"] == 13 * 1024**3
    assert marzban.users[username]["status"] == "active"
    # QR کانفیگ هم ارسال شده
    assert len(bot.photos) == 1
    assert "افزایش یافت" in bot.messages[0]["text"] or any(
        "افزایش" in m["text"] for m in bot.messages
    )


@pytest.mark.asyncio
async def test_volume_topup_via_activate_volume_topup_direct():
    username = f"falcon_{USER_ID}_cfg1"
    marzban = FakeMarzban()
    bot = FakeBot()
    order = _order(
        id=201, plan_name="volume_topup", kind="volume_topup",
        extra_gb=5, renew_username=username, config_name=None, amount=15_000,
    )
    ctx = _ctx(bot, FakeDB(order, {}), marzban)
    ok = await activate_volume_topup(ctx, order)
    assert ok is True
    assert marzban.extended == [(username, 5)]


# ───────────── ۴) دکمه‌ها و کیبوردها ─────────────


def test_invite_button_uses_copy_text_not_url():
    kb = trial_invite_keyboard("FalconVPNs_bot", USER_ID)
    button = kb.inline_keyboard[0][0]
    assert button.text == "🔗 کپی لینک دعوت"
    # نباید url داشته باشد (قبلاً با url ربات را start می‌کرد)
    assert button.url is None
    copy_text = (button.api_kwargs or {}).get("copy_text") or {}
    assert copy_text.get("text") == f"https://t.me/FalconVPNs_bot?start=ref_{USER_ID}"


def test_guide_button_hidden_when_setting_off():
    kb = service_detail_keyboard(
        f"falcon_{USER_ID}_x", "active", show_guide=False
    )
    texts = [b.text for row in kb.inline_keyboard for b in row]
    assert not any("راهنمای اتصال" in t for t in texts)
    assert any("دریافت کانفیگ" in t for t in texts)


def test_guide_button_shown_when_setting_on():
    kb = service_detail_keyboard(
        f"falcon_{USER_ID}_x", "active", guide_url="https://x/s/t/", show_guide=True
    )
    buttons = [b for row in kb.inline_keyboard for b in row]
    guide = [b for b in buttons if "راهنمای اتصال" in b.text]
    assert guide and guide[0].url == "https://x/s/t/"


def test_add_volume_button_only_for_expired_or_limited():
    for status in ("expired", "limited"):
        kb = service_detail_keyboard(f"falcon_{USER_ID}_x", status)
        texts = [b.text for row in kb.inline_keyboard for b in row]
        assert any("افزایش حجم" in t for t in texts), status
    for status in ("active", "disabled"):
        kb = service_detail_keyboard(f"falcon_{USER_ID}_x", status)
        texts = [b.text for row in kb.inline_keyboard for b in row]
        assert not any("افزایش حجم" in t for t in texts), status


def test_volume_topup_keyboard_callbacks():
    kb = volume_topup_keyboard(f"falcon_{USER_ID}_x")
    datas = [b.callback_data for row in kb.inline_keyboard for b in row]
    assert f"svc:addvolgb:falcon_{USER_ID}_x:3" in datas
    assert f"svc:addvolc:falcon_{USER_ID}_x" in datas


def test_qr_png_is_valid_png():
    png = make_config_qr_png("vless://demo@1.2.3.4:443#x")
    assert png[:8] == b"\x89PNG\r\n\x1a\n"


# ───────────── ۵) RTL / تاریخ / آیدی ─────────────


def test_to_shamsi_is_ltr_isolated():
    text = to_shamsi(1765000000)
    assert LRI in text and PDI in text
    # ترتیب: تاریخ (سال/ماه/روز) بعد ساعت — داخل ایزوله LTR
    inner = text.replace(LRI, "").replace(PDI, "")
    assert "/" in inner and ":" in inner


def test_rtl_prefixes_each_line():
    out = rtl("خط اول\nخط دوم")
    lines = out.split("\n")
    assert all(line.startswith(RLM) for line in lines)


# ───────────── ۶) دیتابیس واقعی: قیمت‌گذاری و سفارش ─────────────


@pytest.mark.asyncio
async def test_real_db_volume_pricing_3000_per_gb(tmp_path):
    """روی دیتابیس SQLite تازه: همهٔ پلن‌های حجمی = گیگ × ۳۰۰۰."""
    from database import Database

    db = Database(tmp_path / "t.db")
    await db.connect()
    try:
        rows = await db._fetchall(
            "SELECT id, data_limit_gb, price, category FROM plans"
        )
        volume = [r for r in rows if (r["category"] or "volume") == "volume" and int(r["data_limit_gb"] or 0) > 0]
        assert volume, "پلن حجمی پیدا نشد"
        for r in volume:
            assert int(r["price"]) == int(r["data_limit_gb"]) * 3000, (
                f"{r['id']}: {r['price']} != {r['data_limit_gb']}*3000"
            )
        # نامحدود دست نمی‌خورد
        unl = [r for r in rows if r["category"] == "unlimited"]
        for r in unl:
            assert int(r["price"]) > 0
        # پلن تستی هم دست نمی‌خورد (قیمت ۰)
        trial = [r for r in rows if r["category"] == "trial"]
        for r in trial:
            assert int(r["price"] or 0) == 0

        # سفارش volume_topup با ستون‌های جدید ذخیره می‌شود
        await db.create_user(USER_ID, "testuser", "Test")
        oid = await db.create_order(
            user_id=USER_ID,
            plan_name="volume_topup",
            amount=9_000,
            payment_method="pending",
            renew_username=f"falcon_{USER_ID}_x",
            quantity=1,
            unit_price=9_000,
            kind="volume_topup",
            extra_gb=3,
        )
        order = await db.get_order(oid)
        assert order["kind"] == "volume_topup"
        assert int(order["extra_gb"]) == 3
        assert order["renew_username"] == f"falcon_{USER_ID}_x"
    finally:
        await db.close()


@pytest.mark.asyncio
async def test_real_db_second_boot_does_not_reprice(tmp_path):
    """پرچم یک‌بارمصرف: بوت دوم قیمت‌های ویرایش‌شدهٔ ادمین را بازنویسی نمی‌کند."""
    from database import Database

    path = tmp_path / "t2.db"
    db = Database(path)
    await db.connect()
    await db._execute("UPDATE plans SET price = 111 WHERE id = 'vol_20_1'")
    await db.close()

    db2 = Database(path)
    await db2.connect()
    try:
        row = await db2._fetchone("SELECT price FROM plans WHERE id = 'vol_20_1'")
        assert int(row["price"]) == 111
    finally:
        await db2.close()


# ───────────── ۷)Increase حجم از مسیر متن کاربر ─────────────


class _Msg:
    def __init__(self, text: str = ""):
        self.text = text
        self.replies: list[tuple[str, object]] = []

    async def reply_text(self, text, **kwargs):
        self.replies.append((text, kwargs))


@pytest.mark.asyncio
async def test_extra_gb_text_flow_creates_order(tmp_path):
    """کاربر عدد گیگ می‌فرستد → سفارش volume_topup با مبلغ صحیح ساخته می‌شود."""
    from database import Database
    from handlers.services import handle_extra_gb_text

    db = Database(tmp_path / "t3.db")
    await db.connect()
    await db.create_user(USER_ID, "testuser", "Test")
    bot = FakeBot()
    ctx = SimpleNamespace(
        bot=bot,
        bot_data={"db": db, "marzban": FakeMarzban()},
        user_data={"awaiting_extra_gb": True, "addvol_username": f"falcon_{USER_ID}_old"},
    )
    update = SimpleNamespace(
        message=_Msg("۳"),
        callback_query=None,
        effective_user=SimpleNamespace(id=USER_ID),
    )
    try:
        await handle_extra_gb_text(update, ctx)
        order_id = ctx.user_data.get("order_id")
        assert order_id
        order = await db.get_order(order_id)
        assert order["kind"] == "volume_topup"
        assert int(order["extra_gb"]) == 3
        assert int(order["amount"]) == 9_000
    finally:
        await db.close()


@pytest.mark.asyncio
async def test_extra_gb_text_persian_digits(tmp_path):
    from database import Database
    from handlers.services import handle_extra_gb_text

    db = Database(tmp_path / "t4.db")
    await db.connect()
    await db.create_user(USER_ID, "testuser", "Test")
    ctx = SimpleNamespace(
        bot=FakeBot(),
        bot_data={"db": db, "marzban": FakeMarzban()},
        user_data={"awaiting_extra_gb": True, "addvol_username": f"falcon_{USER_ID}_old"},
    )
    update = SimpleNamespace(
        message=_Msg("۵"),
        callback_query=None,
        effective_user=SimpleNamespace(id=USER_ID),
    )
    try:
        await handle_extra_gb_text(update, ctx)
        order = await db.get_order(ctx.user_data["order_id"])
        assert int(order["extra_gb"]) == 5
        assert int(order["amount"]) == 15_000
    finally:
        await db.close()


@pytest.mark.asyncio
async def test_config_name_invalid_count_does_not_crash(tmp_path):
    """وقتی تعداد نام اشتباه است، نباید Exception مدیریت‌نشده به‌وجود بیاید."""
    from database import Database
    from handlers.buy import handle_config_name_text

    db = Database(tmp_path / "t5.db")
    await db.connect()
    await db.create_user(USER_ID, "testuser", "Test")
    bot = FakeBot()
    msg = FakeMessage("ashkan1\nashkan2\nashkan3")
    ctx = SimpleNamespace(
        bot=bot,
        bot_data={"db": db, "marzban": FakeMarzban()},
        user_data={"plan_key": "vol_20_1", "quantity": 2, "awaiting_config_name": True},
    )
    update = SimpleNamespace(
        message=msg,
        callback_query=None,
        effective_user=SimpleNamespace(id=USER_ID),
    )
    try:
        # مهم این است که تابع بدون Exception مدیریت‌نشده return کند
        await handle_config_name_text(update, ctx)
        # اگر اینجا رسیدیم یعنی Exception مدیریت شده است
        assert True
    finally:
        await db.close()
