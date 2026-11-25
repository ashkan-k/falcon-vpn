"""ترتیب ارسال پیام فعال‌سازی: اول QR کد، بعد متن کانفیگ.

اجرا با pytest:   pytest tests/test_activation_order.py -v
اجرا بدون pytest: python tests/test_activation_order.py
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

BOT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BOT_ROOT))

from handlers.shop import send_activation_messages  # noqa: E402


class FakeBot:
    """ربات تلگرام قلابی که فقط ترتیب و محتوای فراخوانی‌ها را ثبت می‌کند."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []

    async def send_photo(self, **kwargs) -> None:
        self.calls.append(("photo", kwargs))

    async def send_message(self, **kwargs) -> None:
        self.calls.append(("text", kwargs))


def test_qr_photo_is_sent_before_the_config_text() -> None:
    bot = FakeBot()
    asyncio.run(send_activation_messages(bot, 42, "CONFIG TEXT", "MENU", "vless://demo"))

    order = [name for name, _ in bot.calls]
    assert order == ["photo", "text"], f"ترتیب اشتباه است: {order}"

    caption = bot.calls[0][1]["caption"]
    assert "QR" in caption, "کپشن QR ارسال نشد"
    assert bot.calls[0][1]["chat_id"] == 42

    assert bot.calls[1][1]["text"] == "CONFIG TEXT"
    assert bot.calls[1][1]["reply_markup"] == "MENU", "منو باید همراه متن کانفیگ برود"
    assert bot.calls[1][1]["chat_id"] == 42


def test_text_still_sent_when_there_is_no_link() -> None:
    bot = FakeBot()
    asyncio.run(send_activation_messages(bot, 7, "ONLY TEXT", "MENU", None))

    assert [name for name, _ in bot.calls] == ["text"]
    assert bot.calls[0][1]["text"] == "ONLY TEXT"


def test_text_is_still_delivered_if_the_qr_fails() -> None:
    class BrokenBot(FakeBot):
        async def send_photo(self, **kwargs) -> None:
            raise RuntimeError("telegram down")

    bot = BrokenBot()
    asyncio.run(send_activation_messages(bot, 9, "TEXT AFTER FAILURE", "MENU", "vless://demo"))

    assert [name for name, _ in bot.calls] == ["text"], "خطای QR نباید مانع ارسال متن شود"
    assert bot.calls[0][1]["text"] == "TEXT AFTER FAILURE"


if __name__ == "__main__":
    failures = 0
    for name, func in sorted(globals().items()):
        if name.startswith("test_") and callable(func):
            try:
                func()
                print(f"PASS  {name}")
            except AssertionError as exc:
                failures += 1
                print(f"FAIL  {name}: {exc}")
    print(f"\n{'ALL PASSED' if not failures else str(failures) + ' FAILED'} — {3 - failures}/3")
    sys.exit(1 if failures else 0)
