"""ترتیب ارسال کانفیگ از سمت پنل: اول تصویر QR، بعد متن کانفیگ."""
from __future__ import annotations

from unittest import mock

from django.test import SimpleTestCase


class QrOrderTests(SimpleTestCase):
    def test_qr_photo_precedes_text(self) -> None:
        calls: list[str] = []

        with (
            mock.patch("panel.views._telegram_send_photo", side_effect=lambda *a, **k: calls.append("photo") or True),
            mock.patch("panel.views._telegram_send", side_effect=lambda *a, **k: calls.append("text") or True),
            mock.patch("panel.services.make_config_qr_png", return_value=b"\x89PNG-test"),
        ):
            from panel.views import _telegram_send_config

            _telegram_send_config(123, "CONFIG TEXT", "vless://demo")

        self.assertEqual(calls, ["photo", "text"])

    def test_text_only_when_no_direct_link(self) -> None:
        calls: list[str] = []

        with (
            mock.patch("panel.views._telegram_send_photo", side_effect=lambda *a, **k: calls.append("photo") or True),
            mock.patch("panel.views._telegram_send", side_effect=lambda *a, **k: calls.append("text") or True),
        ):
            from panel.views import _telegram_send_config

            _telegram_send_config(123, "CONFIG TEXT", None)

        self.assertEqual(calls, ["text"])

    def test_text_survives_a_qr_failure(self) -> None:
        calls: list[str] = []

        with (
            mock.patch("panel.views._telegram_send_photo", side_effect=RuntimeError("boom")),
            mock.patch("panel.views._telegram_send", side_effect=lambda *a, **k: calls.append("text") or True),
            mock.patch("panel.services.make_config_qr_png", return_value=b"png"),
        ):
            from panel.views import _telegram_send_config

            _telegram_send_config(123, "CONFIG TEXT", "vless://demo")

        self.assertEqual(calls, ["text"])
