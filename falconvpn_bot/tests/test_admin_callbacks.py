"""دسترسی ادمین‌های ربات: هر دو اکانت باید بتوانند تایید/رد کنند.

اجرا:  python tests/test_admin_callbacks.py
   یا:  pytest tests/test_admin_callbacks.py -v
"""
from __future__ import annotations

import asyncio
import os
import sys
import types
from pathlib import Path

BOT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BOT_ROOT))

# config فقط با BOT_TOKEN بالا می‌آید؛ در تست مقدار ساختگی می‌گذاریم
os.environ.setdefault("BOT_TOKEN", "123:TEST")

AMIR = 121248151      # @amir9258
ASHKAN = 380721617    # @ashkan_k81
STRANGER = 999999     # کاربر عادی


class FakeQuery:
    """CallbackQuery قلابی که پاسخ‌ها را ثبت می‌کند."""

    def __init__(self, data: str) -> None:
        self.data = data
        self.answers: list[dict] = []
        self.edits: list[str] = []

    async def answer(self, text: str | None = None, show_alert: bool = False) -> None:
        if len(self.answers) >= 1:
            raise RuntimeError("Query is too old / already answered")
        self.answers.append({"text": text, "show_alert": show_alert})

    async def edit_message_text(self, text: str, **kwargs) -> None:
        self.edits.append(text)


class FakeUser:
    def __init__(self, user_id: int) -> None:
        self.id = user_id


class FakeUpdate:
    def __init__(self, user_id: int, data: str) -> None:
        self.callback_query = FakeQuery(data)
        self.effective_user = FakeUser(user_id)


class FakeDB:
    def __init__(self) -> None:
        self.status_updates: list[tuple[int, str]] = []
        self.banned: list[int] = []
        self.order_status = "awaiting_review"
        self.reviewed_by = None

    async def get_order(self, order_id: int) -> dict:
        return {
            "id": order_id,
            "user_id": 555,
            "plan_name": "plan_5g",
            "amount": 35000,
            "status": self.order_status,
            "reviewed_by": self.reviewed_by,
        }

    async def claim_order_for_review(self, order_id: int, admin_id: int) -> bool:
        if self.order_status not in {"pending", "awaiting_review"}:
            return False
        if self.reviewed_by not in (None, 0, admin_id):
            return False
        self.reviewed_by = admin_id
        return True

    async def release_order_claim(self, order_id: int, admin_id: int) -> None:
        if self.reviewed_by == admin_id:
            self.reviewed_by = None

    async def update_order_status(self, order_id: int, status: str) -> None:
        self.status_updates.append((order_id, status))
        self.order_status = status

    async def update_order_payments_status(self, order_id: int, status: str) -> None:
        self.status_updates.append((order_id, f"pay:{status}"))

    async def ban_user(self, user_id: int) -> None:
        self.banned.append(user_id)

    async def unban_user(self, user_id: int) -> None:
        self.banned.remove(user_id)


class FakeBot:
    def __init__(self) -> None:
        self.sent: list[dict] = []

    async def send_message(self, **kwargs) -> None:
        self.sent.append(kwargs)


class FakeContext:
    def __init__(self, db: FakeDB) -> None:
        self.bot_data = {"db": db}
        self.bot = FakeBot()


def load_admin_module(admin_ids: list[int]):
    """admin.py را با ADMIN_IDS مشخص بارگذاری می‌کند (config ماژول سراسری است)."""
    import importlib

    import config

    config.ADMIN_IDS = list(admin_ids)
    config.NOTIFY_IDS = list(admin_ids)
    if "handlers.admin" in sys.modules:
        return importlib.reload(sys.modules["handlers.admin"])
    return importlib.import_module("handlers.admin")


def patch_activate(monkeypatch_none, calls: list[tuple[int, int]]):
    """activate_subscription واقعی را با یک استاب موفق جایگزین می‌کند."""
    shop = types.ModuleType("handlers.shop")

    async def activate_subscription(context, user_id, order_id):
        calls.append((user_id, order_id))
        return True

    shop.activate_subscription = activate_subscription
    sys.modules["handlers.shop"] = shop


def test_both_admins_can_approve() -> None:
    calls: list[tuple[int, int]] = []
    patch_activate(None, calls)
    admin = load_admin_module([AMIR, ASHKAN])

    for admin_id in (AMIR, ASHKAN):
        db = FakeDB()
        context = FakeContext(db)
        update = FakeUpdate(admin_id, "approve:134")
        asyncio.run(admin.approve_order(update, context))

        assert calls[-1] == (555, 134), f"ادمین {admin_id} سفارش را فعال نکرد"
        assert update.callback_query.answers == [{"text": None, "show_alert": False}], (
            f"ادمین {admin_id} باید بی‌خطا پاسخ بگیرد: {update.callback_query.answers}"
        )
        assert any("تایید" in t for t in update.callback_query.edits), update.callback_query.edits


def test_stranger_sees_an_alert_and_nothing_happens() -> None:
    calls: list[tuple[int, int]] = []
    patch_activate(None, calls)
    admin = load_admin_module([AMIR, ASHKAN])

    db = FakeDB()
    context = FakeContext(db)
    update = FakeUpdate(STRANGER, "approve:134")
    asyncio.run(admin.approve_order(update, context))

    assert calls == [], "کاربر غیرادمین نباید بتواند اشتراک را فعال کند"
    assert update.callback_query.answers == [{"text": "⛔ دسترسی ندارید", "show_alert": True}], (
        f"کاربر غیرادمین باید هشدار ببیند، نه سکوت: {update.callback_query.answers}"
    )
    assert update.callback_query.edits == []


def test_stranger_cannot_reject_either() -> None:
    patch_activate(None, [])
    admin = load_admin_module([AMIR, ASHKAN])

    db = FakeDB()
    update = FakeUpdate(STRANGER, "reject:134")
    asyncio.run(admin.reject_order(update, FakeContext(db)))

    assert db.status_updates == [], "غیرادمین نباید بتواند سفارش را رد کند"
    assert update.callback_query.answers[0]["show_alert"] is True


def test_ashkan_can_reject() -> None:
    patch_activate(None, [])
    admin = load_admin_module([AMIR, ASHKAN])

    db = FakeDB()
    update = FakeUpdate(ASHKAN, "reject:200")
    asyncio.run(admin.reject_order(update, FakeContext(db)))

    assert (200, "failed") in db.status_updates, db.status_updates
    assert (200, "pay:failed") in db.status_updates, db.status_updates


if __name__ == "__main__":
    checks = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failed = 0
    for func in checks:
        try:
            func()
            print(f"PASS  {func.__name__}")
        except AssertionError as exc:
            failed += 1
            print(f"FAIL  {func.__name__}: {exc}")
    print(f"\n{'ALL PASSED' if not failed else str(failed) + ' FAILED'} — {len(checks) - failed}/{len(checks)}")
    sys.exit(1 if failed else 0)
