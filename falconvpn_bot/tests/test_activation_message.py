"""پیام موفقیت خرید فقط باید لینک اشتراک واقعی را نشان بدهد."""
from __future__ import annotations

import html
import unittest

import handlers.shop as shop
from utils.helpers import (
    build_activation_message,
    extract_direct_link,
    extract_subscription_url,
    normalize_subscription_url,
)

BASE = "https://panel.example.com"
SUB_PATH = "/sub/user-token-example"
VLESS = "vless://11111111-1111-1111-1111-111111111111@example.com:443?type=tcp#direct"


class SubscriptionUrlTests(unittest.TestCase):
    def test_relative_sub_path_becomes_full_url(self) -> None:
        url = normalize_subscription_url(SUB_PATH, BASE)
        self.assertEqual(url, BASE + SUB_PATH)

    def test_absolute_sub_url_is_kept(self) -> None:
        absolute = "https://cdn.example.com/sub/abc"
        self.assertEqual(normalize_subscription_url(absolute, BASE), absolute)

    def test_direct_vless_is_rejected(self) -> None:
        self.assertIsNone(normalize_subscription_url(VLESS, BASE))

    def test_missing_or_unrelated_values_are_rejected(self) -> None:
        self.assertIsNone(normalize_subscription_url("", BASE))
        self.assertIsNone(normalize_subscription_url("https://example.com/other", BASE))
        self.assertIsNone(normalize_subscription_url(SUB_PATH, ""))

    def test_extract_prefers_subscription_and_skips_vless(self) -> None:
        payload = {
            "links": [VLESS, "vmess://abc"],
            "subscription_url": SUB_PATH,
        }
        self.assertEqual(extract_subscription_url(payload, BASE), BASE + SUB_PATH)

    def test_extract_can_use_sub_link_when_field_missing(self) -> None:
        payload = {"links": [VLESS, "https://panel.example.com/sub/from-links"]}
        self.assertEqual(
            extract_subscription_url(payload, BASE),
            "https://panel.example.com/sub/from-links",
        )

    def test_extract_returns_none_when_only_direct_links_exist(self) -> None:
        self.assertIsNone(extract_subscription_url({"links": [VLESS]}, BASE))
        self.assertIsNone(extract_subscription_url(None, BASE))


VLESS_OLD = (
    "vless://11111111-1111-1111-1111-111111111111@example.com:2087"
    "?security=reality&type=tcp#old"
)
VLESS_READY = (
    "vless://11111111-1111-1111-1111-111111111111@example.com:443"
    "?security=reality&type=tcp&sni=www.cloudflare.com#ready"
)
VLESS_VISION = (
    "vless://11111111-1111-1111-1111-111111111111@example.com:443"
    "?security=reality&type=tcp&flow=xtls-rprx-vision#vision"
)


class DirectLinkTests(unittest.TestCase):
    def test_prefers_port_443_without_vision(self) -> None:
        payload = {"links": [VLESS_OLD, VLESS, VLESS_VISION, VLESS_READY]}
        self.assertEqual(extract_direct_link(payload), VLESS_READY)

    def test_returns_none_without_vless(self) -> None:
        self.assertIsNone(extract_direct_link({"links": ["vmess://abc"]}))
        self.assertIsNone(extract_direct_link(None))


class ActivationMessageTests(unittest.TestCase):
    def test_success_message_shows_copyable_vless_link(self) -> None:
        text = build_activation_message(
            plan_name="۱۰ گیگابایت — ۱ ماهه",
            data_limit_gb=10,
            days=30,
            marzban_username="falcon_1_abcd",
            direct_link=VLESS_READY,
        )
        self.assertIn("🔗 <b>لینک اتصال شما</b>", text)
        self.assertIn(
            f"<code>{html.escape(VLESS_READY, quote=False)}</code>", text
        )
        self.assertNotIn("/sub/", text)
        self.assertNotIn("Subscription URL", text)
        self.assertIn("Import from clipboard", text)
        self.assertIn("۱۰ گیگابایت — ۱ ماهه", text)
        self.assertIn("10 GB", text)
        self.assertIn("30 روز", text)
        self.assertIn("falcon_1_abcd", text)
        self.assertIn("با تشکر از انتخاب شما — Falcon VPN", text)

    def test_missing_link_does_not_invent_one(self) -> None:
        text = build_activation_message(
            plan_name="پلن",
            data_limit_gb=5,
            days=30,
            marzban_username="falcon_2_wxyz",
            direct_link=None,
        )
        self.assertNotIn("vless://", text)
        self.assertNotIn("http://", text)
        self.assertNotIn("https://", text)
        self.assertIn("لینک اتصال از سرور دریافت نشد", text)
        self.assertIn("پلن", text)
        self.assertIn("falcon_2_wxyz", text)


class _DB:
    def __init__(self) -> None:
        self.username = None
        self.order_status = None
        self.payment_status = None

    async def get_order(self, order_id: int) -> dict:
        return {"id": order_id, "plan_name": "plan_10g", "user_id": 5}

    async def get_plan(self, plan_id: str) -> dict:
        return {"name": "ده گیگ", "data_limit_gb": 10, "days": 30}

    async def set_marzban_username(self, user_id: int, username: str) -> None:
        self.username = (user_id, username)

    async def update_order_status(self, order_id: int, status: str) -> None:
        self.order_status = (order_id, status)

    async def update_order_payments_status(self, order_id: int, status: str) -> None:
        self.payment_status = (order_id, status)

    async def has_used_trial(self, user_id: int) -> bool:
        # در این تست‌ها کاربر تازه‌است و دکمهٔ تست رایگان باید نمایش داده شود
        return False

    async def apply_referral_reward(self, *args, **kwargs):
        return None


class _Marzban:
    def __init__(self, payload: dict) -> None:
        self.payload = payload
        self.created = None

    async def create_fresh_user(
            self, user_id: int, data_limit_gb: int, days: int, name: str | None = None,
            data_limit_bytes: int | None = None,
        ):
        self.created = (user_id, data_limit_gb, days, name)
        suffix = name or "abcd"
        return f"falcon_{user_id}_{suffix}", self.payload

    async def get_user(self, username: str):
        return None


class _Bot:
    def __init__(self) -> None:
        self.sent = None

    async def send_message(self, **kwargs) -> None:
        self.sent = kwargs


class _Context:
    def __init__(self, payload: dict) -> None:
        self.bot_data = {"db": _DB(), "marzban": _Marzban(payload)}
        self.bot = _Bot()
        self.user_data: dict = {}


class ActivateSubscriptionFlowTests(unittest.IsolatedAsyncioTestCase):
    async def test_purchase_activation_sends_direct_link_and_keeps_order_flow(self) -> None:
        context = _Context(
            {
                "links": [VLESS_READY],
                "subscription_url": SUB_PATH,
            }
        )
        ok = await shop.activate_subscription(context, user_id=5, order_id=41)

        self.assertTrue(ok)
        self.assertEqual(context.bot_data["marzban"].created, (5, 10, 30, None))
        self.assertEqual(context.bot_data["db"].order_status, (41, "paid"))
        self.assertEqual(context.bot_data["db"].payment_status, (41, "paid"))
        self.assertEqual(context.bot_data["db"].username, (5, "falcon_5_abcd"))
        text = context.bot.sent["text"]
        self.assertIn(
            f"<code>{html.escape(VLESS_READY, quote=False)}</code>", text
        )
        self.assertNotIn("/sub/", text)
        self.assertEqual(context.bot.sent["chat_id"], 5)

    async def test_missing_direct_link_does_not_fail_paid_order_or_fake_a_link(self) -> None:
        context = _Context({"links": [], "subscription_url": SUB_PATH})
        ok = await shop.activate_subscription(context, user_id=5, order_id=42)

        self.assertTrue(ok)
        self.assertEqual(context.bot_data["db"].order_status, (42, "paid"))
        text = context.bot.sent["text"]
        self.assertNotIn("vless://", text)
        self.assertNotIn("https://", text)
        self.assertIn("لینک اتصال از سرور دریافت نشد", text)


if __name__ == "__main__":
    unittest.main()
