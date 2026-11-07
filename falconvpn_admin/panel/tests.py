"""تست‌های منطق هشدار حجم falcon_watch (پیام ۸۰٪ و پیام اتمام حجم)."""
from __future__ import annotations

from unittest import mock

from django.test import TestCase

from panel.management.commands import falcon_watch
from panel.management.commands.falcon_watch import (
    VOLUME_TIERS,
    is_volume_exhausted,
    send_volume_alerts,
    volume_percent,
)
from panel.models import AlertLog

GB = 1024 ** 3
USER_ID = 1234567890
CYCLE_EXPIRE = 1_800_000_000


def make_data(*, limit_gb: int, used_gb: float, status: str = "active", expire: int = CYCLE_EXPIRE) -> dict:
    return {
        "username": f"falcon_{USER_ID}",
        "status": status,
        "data_limit": int(limit_gb * GB),
        "used_traffic": int(used_gb * GB),
        "expire": expire,
    }


class VolumeAlertTests(TestCase):
    def setUp(self):
        self.sent: list[tuple[int, str]] = []
        patcher = mock.patch.object(falcon_watch, "_telegram_send", self._capture)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _capture(self, chat_id: int, text: str) -> bool:
        self.sent.append((int(chat_id), text))
        return True

    @property
    def texts(self) -> str:
        return "\n".join(text for _, text in self.sent)

    def kinds(self) -> list[str]:
        return list(AlertLog.objects.order_by("id").values_list("kind", flat=True))

    def test_displayed_percent_is_rounded_not_floored(self):
        send_volume_alerts(USER_ID, make_data(limit_gb=10, used_gb=8.2))
        self.assertIn("(<b>۸۲٪</b>)", self.texts)
        self.assertIn("<b>۸.۲</b> از <b>۱۰.۰</b> گیگ", self.texts)

    def test_below_threshold_sends_nothing(self):
        sent = send_volume_alerts(USER_ID, make_data(limit_gb=10, used_gb=7.9))
        self.assertEqual(sent, [])
        self.assertEqual(self.sent, [])

    def test_percent_and_exhausted_helpers(self):
        self.assertAlmostEqual(volume_percent(make_data(limit_gb=10, used_gb=8)), 80.0)
        self.assertFalse(is_volume_exhausted(make_data(limit_gb=10, used_gb=8)))
        self.assertTrue(is_volume_exhausted(make_data(limit_gb=10, used_gb=10)))
        self.assertTrue(is_volume_exhausted(make_data(limit_gb=10, used_gb=3, status="limited")))

    def test_eighty_percent_alert_sends_at_most_once_per_cycle(self):
        data = make_data(limit_gb=10, used_gb=8.2)
        for _ in range(10):
            send_volume_alerts(USER_ID, data)
        self.assertEqual(len(self.sent), 1)
        self.assertIn("بیش از <b>۸۰٪</b>", self.texts)
        self.assertEqual(self.kinds(), ["volume_80"])

    def test_ninety_percent_alert_is_the_only_second_send(self):
        send_volume_alerts(USER_ID, make_data(limit_gb=10, used_gb=8.2))
        self.assertEqual(len(self.sent), 1)

        # بین ۸۰ تا ۹۰ درصد نباید پیام تازه‌ای برود
        for used in (8.3, 8.7, 8.95):
            for _ in range(3):
                send_volume_alerts(USER_ID, make_data(limit_gb=10, used_gb=used))
        self.assertEqual(len(self.sent), 1)

        for _ in range(5):
            send_volume_alerts(USER_ID, make_data(limit_gb=10, used_gb=9.4))
        self.assertEqual(len(self.sent), 2)
        self.assertIn("بیش از <b>۹۰٪</b>", self.texts)
        self.assertEqual(self.kinds(), ["volume_80", "volume_90"])

    def test_ninety_percent_jump_sends_one_message_per_run(self):
        # کاربر بین دو اجرا از زیر ۸۰٪ به بالای ۹۰٪ می‌رسد → دو پیام پشت سر هم نه
        sent = send_volume_alerts(USER_ID, make_data(limit_gb=10, used_gb=9.5))
        self.assertEqual(sent, ["volume_80"])
        self.assertEqual(len(self.sent), 1)
        sent = send_volume_alerts(USER_ID, make_data(limit_gb=10, used_gb=9.5))
        self.assertEqual(sent, ["volume_90"])
        self.assertEqual(len(self.sent), 2)
        sent = send_volume_alerts(USER_ID, make_data(limit_gb=10, used_gb=9.5))
        self.assertEqual(sent, [])
        self.assertEqual(len(self.sent), 2)

    def test_total_volume_alerts_capped_at_two_per_cycle(self):
        for used in (8.1, 8.5, 8.9, 9.1, 9.5, 9.9):
            for _ in range(4):
                send_volume_alerts(USER_ID, make_data(limit_gb=10, used_gb=used))
        self.assertEqual(len(self.sent), len(VOLUME_TIERS))

    def test_exhausted_volume_sends_finished_message_instead_of_percent_alert(self):
        data = make_data(limit_gb=10, used_gb=10, status="limited")
        for _ in range(6):
            sent = send_volume_alerts(USER_ID, data)
        self.assertEqual(sent, [])
        self.assertEqual(len(self.sent), 1)
        self.assertIn("حجم شما به اتمام رسیده است", self.texts)
        self.assertNotIn("۸۰٪", self.texts)
        self.assertEqual(self.kinds(), ["volume_full"])

    def test_exhausted_after_previous_percent_alerts_does_not_repeat_percent(self):
        send_volume_alerts(USER_ID, make_data(limit_gb=10, used_gb=8.2))
        send_volume_alerts(USER_ID, make_data(limit_gb=10, used_gb=9.2))
        before = len(self.sent)
        for _ in range(5):
            send_volume_alerts(USER_ID, make_data(limit_gb=10, used_gb=10, status="limited"))
        self.assertEqual(len(self.sent), before + 1)
        self.assertIn("حجم شما به اتمام رسیده است", self.texts)
        self.assertEqual(self.kinds(), ["volume_80", "volume_90", "volume_full"])

    def test_renewed_cycle_resets_the_counters(self):
        send_volume_alerts(USER_ID, make_data(limit_gb=10, used_gb=8.2))
        send_volume_alerts(USER_ID, make_data(limit_gb=10, used_gb=9.2))
        send_volume_alerts(USER_ID, make_data(limit_gb=10, used_gb=10, status="limited"))
        self.assertEqual(len(self.sent), 3)

        # تمدید: حجم و انقضا عوض می‌شوند → شمارش از نو
        renewed = make_data(limit_gb=20, used_gb=17, expire=CYCLE_EXPIRE + 30 * 86400)
        send_volume_alerts(USER_ID, renewed)
        send_volume_alerts(USER_ID, renewed)
        self.assertEqual(len(self.sent), 4)
        self.assertEqual(self.kinds().count("volume_80"), 2)

    def test_no_data_limit_sends_nothing(self):
        send_volume_alerts(USER_ID, make_data(limit_gb=0, used_gb=0))
        self.assertEqual(self.sent, [])
        self.assertEqual(self.kinds(), [])

    def test_failed_send_is_not_logged(self):
        with mock.patch.object(falcon_watch, "_telegram_send", return_value=False):
            send_volume_alerts(USER_ID, make_data(limit_gb=10, used_gb=8.2))
        self.assertEqual(self.kinds(), [])
        # تلاش دوباره در اجراهای بعدی مجاز است
        send_volume_alerts(USER_ID, make_data(limit_gb=10, used_gb=8.2))
        self.assertEqual(self.kinds(), ["volume_80"])
