"""تاریخ شمسی پنل: LTR، اول تاریخ بعد ساعت، naive=Tehran."""
from __future__ import annotations

import unittest
from datetime import date, datetime
from zoneinfo import ZoneInfo

from panel.jalali import LRI, PDI, format_jalali, format_jalali_html, to_jalali
from panel.templatetags.jalali_tags import jdate

TEHRAN = ZoneInfo("Asia/Tehran")


class JalaliDisplayTests(unittest.TestCase):
    def test_december_2026_is_azar(self) -> None:
        self.assertEqual(to_jalali(2026, 12, 3), (1405, 9, 12))

    def test_naive_sqlite_local_not_shifted_by_utc(self) -> None:
        # ذخیره ربات با localtime تهران — نباید ۳٫۵ ساعت جلو برود
        naive = datetime(2026, 12, 3, 15, 12, 39)
        text = format_jalali(naive, isolate=False)
        self.assertEqual(text, "۱۴۰۵/۰۹/۱۲ ۱۵:۱۲")

    def test_django_mislabelled_utc_wall_clock_stays_tehran(self) -> None:
        # Django روی SQLite همان ۱۵:۱۲ را +00:00 می‌چسباند
        from datetime import timezone as dt_timezone

        labelled = datetime(2026, 12, 3, 15, 12, 39, tzinfo=dt_timezone.utc)
        text = format_jalali(labelled, isolate=False)
        self.assertEqual(text, "۱۴۰۵/۰۹/۱۲ ۱۵:۱۲")

    def test_real_utc_timestamp_converts(self) -> None:
        from datetime import timezone as dt_timezone

        utc_noon = datetime(2026, 12, 3, 12, 0, 0, tzinfo=dt_timezone.utc)
        text = format_jalali(utc_noon, isolate=False, sqlite_local=False)
        self.assertEqual(text, "۱۴۰۵/۰۹/۱۲ ۱۵:۳۰")

    def test_datetime_order_date_then_time(self) -> None:
        aware = datetime(2026, 12, 3, 15, 12, 39, tzinfo=TEHRAN)
        text = format_jalali(aware, isolate=False)
        date_part, time_part = text.split(" ")
        self.assertEqual(date_part, "۱۴۰۵/۰۹/۱۲")
        self.assertEqual(time_part, "۱۵:۱۲")
        self.assertLess(text.index("۱۴۰۵"), text.index("۱۵:۱۲"))

    def test_isolate_marks_wrap_display_text(self) -> None:
        text = format_jalali(datetime(2026, 12, 3, 15, 12, 39, tzinfo=TEHRAN))
        self.assertTrue(text.startswith(LRI))
        self.assertTrue(text.endswith(PDI))

    def test_jdate_filter_emits_ltr_span(self) -> None:
        html = str(jdate(datetime(2026, 12, 3, 15, 12, 39, tzinfo=TEHRAN)))
        self.assertIn('class="date-ltr"', html)
        self.assertIn('dir="ltr"', html)
        self.assertIn("۱۴۰۵/۰۹/۱۲ ۱۵:۱۲", html)
        # ترتیب منطقی: سال قبل از ساعت
        self.assertLess(html.index("۱۴۰۵"), html.index("۱۵:۱۲"))

    def test_html_helper_matches_filter(self) -> None:
        value = datetime(2026, 12, 4, 10, 0, 0, tzinfo=TEHRAN)
        self.assertEqual(str(jdate(value)), str(format_jalali_html(value)))

    def test_date_only_and_short(self) -> None:
        day = date(2026, 12, 3)
        self.assertEqual(format_jalali(day, "date", isolate=False), "۱۴۰۵/۰۹/۱۲")
        self.assertIn("۰۹/۱۲", format_jalali(day, "short", isolate=False))

    def test_string_sqlite_value(self) -> None:
        text = format_jalali("2026-12-03 15:12:39", isolate=False)
        self.assertEqual(text, "۱۴۰۵/۰۹/۱۲ ۱۵:۱۲")


if __name__ == "__main__":
    unittest.main()
