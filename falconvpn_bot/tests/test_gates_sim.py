"""شبیه‌سازی کامل حالت تعمیر و فروش فعال."""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from telegram.ext import ApplicationHandlerStop

from handlers import gates


class FakeDB:
    def __init__(self, data: dict[str, str]):
        self.data = dict(data)

    async def get_settings(self, keys: list[str] | None = None) -> dict[str, str]:
        if keys is None:
            return dict(self.data)
        return {k: self.data.get(k, "") for k in keys}


def _make_update(
    *,
    user_id: int = 999001,
    text: str | None = "سلام",
    callback_data: str | None = None,
    chat_id: int = 999001,
):
    bot = AsyncMock()
    bot.send_message = AsyncMock()
    chat = SimpleNamespace(id=chat_id)
    user = SimpleNamespace(id=user_id)

    message = AsyncMock()
    message.reply_text = AsyncMock()
    message.chat = chat

    cq = None
    if callback_data is not None:
        cq = AsyncMock()
        cq.data = callback_data
        cq.message = message
        cq.answer = AsyncMock()

    update = SimpleNamespace(
        effective_user=user,
        effective_chat=chat,
        effective_message=message if callback_data is None else message,
        message=message if callback_data is None else None,
        callback_query=cq,
        get_bot=lambda: bot,
    )
    return update, bot, message, cq


def _ctx(db: FakeDB):
    return SimpleNamespace(bot_data={"db": db})


@pytest.mark.asyncio
async def test_maintenance_blocks_normal_user_message():
    db = FakeDB({"maintenance_mode": "1", "maintenance_message": "تعمیریم"})
    update, bot, message, _ = _make_update(user_id=555)
    with pytest.raises(ApplicationHandlerStop):
        await gates.maintenance_gate(update, _ctx(db))
    bot.send_message.assert_awaited()
    assert "تعمیریم" in bot.send_message.await_args.kwargs["text"]


@pytest.mark.asyncio
async def test_maintenance_blocks_admin_too():
    # ادمین‌های واقعی در config؛ حتی اگر is_admin باشد باید قفل شود
    # مگر callback تأیید سفارش
    db = FakeDB({"maintenance_mode": "1", "maintenance_message": "تعمیریم"})
    update, bot, message, _ = _make_update(user_id=121248151, text="/start")
    with pytest.raises(ApplicationHandlerStop):
        await gates.maintenance_gate(update, _ctx(db))
    bot.send_message.assert_awaited()


@pytest.mark.asyncio
async def test_maintenance_allows_admin_approve_callback():
    db = FakeDB({"maintenance_mode": "1", "maintenance_message": "تعمیریم"})
    update, bot, message, cq = _make_update(
        user_id=121248151, callback_data="approve:123"
    )
    await gates.maintenance_gate(update, _ctx(db))
    bot.send_message.assert_not_awaited()


@pytest.mark.asyncio
async def test_maintenance_off_passes():
    db = FakeDB({"maintenance_mode": "0", "maintenance_message": "تعمیریم"})
    update, bot, message, _ = _make_update(user_id=555)
    await gates.maintenance_gate(update, _ctx(db))
    bot.send_message.assert_not_awaited()


@pytest.mark.asyncio
async def test_shop_disabled_blocks_everyone():
    db = FakeDB({"shop_enabled": "0"})
    update, bot, message, _ = _make_update(user_id=121248151)
    ok = await gates.ensure_shop_enabled(update, _ctx(db))
    assert ok is False
    bot.send_message.assert_awaited()
    assert "فروش" in bot.send_message.await_args.kwargs["text"]


@pytest.mark.asyncio
async def test_shop_enabled_allows():
    db = FakeDB({"shop_enabled": "1"})
    update, bot, message, _ = _make_update(user_id=555)
    ok = await gates.ensure_shop_enabled(update, _ctx(db))
    assert ok is True
    bot.send_message.assert_not_awaited()


@pytest.mark.asyncio
async def test_shop_default_on_when_missing():
    db = FakeDB({})
    update, bot, message, _ = _make_update(user_id=555)
    ok = await gates.ensure_shop_enabled(update, _ctx(db))
    assert ok is True


@pytest.mark.asyncio
async def test_buy_menu_respects_shop_flag(monkeypatch):
    from handlers import buy

    db = FakeDB({"shop_enabled": "0"})
    update, bot, message, _ = _make_update(user_id=777)
    ctx = _ctx(db)
    ctx.user_data = {}
    await buy.show_buy_menu(update, ctx)
    bot.send_message.assert_awaited()
    # نباید منوی خرید فرستاده شود
    message.reply_text.assert_not_awaited()


@pytest.mark.asyncio
async def test_claim_trial_respects_shop_flag():
    from handlers import trial

    db = FakeDB({"shop_enabled": "0"})
    update, bot, message, _ = _make_update(user_id=777)
    ctx = _ctx(db)
    ctx.user_data = {}
    # FakeDB needs has_used_trial if shop were on; shop off returns early
    await trial.claim_trial(update, ctx)
    bot.send_message.assert_awaited()


@pytest.mark.asyncio
async def test_matrix_combinations():
    """جدول حالت‌ها: تعمیر/فروش × کاربر عادی."""
    cases = [
        # maint, shop, expect_maint_stop, expect_shop_ok
        ("0", "1", False, True),
        ("1", "1", True, True),  # shop check wouldn't run if maint stops first
        ("0", "0", False, False),
        ("1", "0", True, False),
    ]
    for maint, shop, expect_stop, expect_shop_ok in cases:
        db = FakeDB(
            {
                "maintenance_mode": maint,
                "maintenance_message": "M",
                "shop_enabled": shop,
            }
        )
        update, bot, message, _ = _make_update(user_id=424242)
        ctx = _ctx(db)
        if expect_stop:
            with pytest.raises(ApplicationHandlerStop):
                await gates.maintenance_gate(update, ctx)
        else:
            await gates.maintenance_gate(update, ctx)
        bot.send_message.reset_mock()
        ok = await gates.ensure_shop_enabled(update, ctx)
        assert ok is expect_shop_ok, (maint, shop, ok)
