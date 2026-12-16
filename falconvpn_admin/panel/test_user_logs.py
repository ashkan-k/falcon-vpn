from __future__ import annotations

from datetime import datetime, timedelta, timezone

from django.contrib.auth.models import User
from django.db import connection
from django.test import SimpleTestCase, TestCase

from panel.models import BotUser


def _ensure_unmanaged_tables():
    statements = [
        """
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT NULL,
            first_name TEXT NULL,
            marzban_username TEXT NULL,
            created_at TEXT NULL,
            is_admin INTEGER DEFAULT 0,
            is_banned INTEGER DEFAULT 0,
            wallet_balance INTEGER DEFAULT 0,
            referred_by INTEGER NULL,
            referral_percent INTEGER NULL,
            trial_used INTEGER DEFAULT 0
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            plan_name TEXT NOT NULL,
            amount INTEGER NOT NULL,
            payment_method TEXT NULL,
            status TEXT DEFAULT 'pending',
            created_at TEXT NULL,
            receipt_file TEXT NULL,
            receipt_note TEXT NULL,
            admin_note TEXT NULL,
            reviewed_at TEXT NULL,
            reviewed_by INTEGER NULL,
            discount_code TEXT NULL,
            server_id INTEGER NULL,
            reseller_user_id INTEGER NULL,
            referral_user_id INTEGER NULL,
            config_name TEXT NULL,
            config_names TEXT NULL,
            renew_username TEXT NULL,
            quantity INTEGER DEFAULT 1,
            unit_price INTEGER NULL,
            kind TEXT DEFAULT 'service',
            extra_gb INTEGER DEFAULT 0,
            refunded INTEGER DEFAULT 0
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            payment_type TEXT NOT NULL,
            reference_id TEXT NULL,
            status TEXT DEFAULT 'pending',
            created_at TEXT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS plans (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            data_limit_gb INTEGER NOT NULL,
            days INTEGER NOT NULL DEFAULT 30,
            price INTEGER NOT NULL,
            emoji TEXT DEFAULT '⚡',
            is_active INTEGER DEFAULT 1,
            sort_order INTEGER DEFAULT 0,
            category TEXT DEFAULT 'volume',
            months INTEGER DEFAULT 1,
            bot_only INTEGER DEFAULT 0
        )
        """,
    ]
    with connection.cursor() as cur:
        for sql in statements:
            cur.execute(sql)
from panel.user_logs import (
    FIELD_CATALOG,
    collect_user_log,
    is_currently_online,
    parse_access_line,
    sanitize_sqlite_user,
)


class AccessLogParseTests(SimpleTestCase):
    def test_parses_standard_xray_access_line(self):
        line = (
            "2026/12/16 11:20:01 from 5.6.7.8:54321 accepted "
            "tcp:instagram.com:443 [VLESS_REALITY_443 >> DIRECT] email: 12.falcon_1_abcd"
        )
        parsed = parse_access_line(line)
        self.assertIsNotNone(parsed)
        self.assertEqual(parsed["source_ip"], "5.6.7.8")
        self.assertEqual(parsed["destination"], "instagram.com")
        self.assertEqual(parsed["email"], "12.falcon_1_abcd")
        self.assertIn("VLESS_REALITY_443", parsed["route"])

    def test_ignores_unrelated_lines(self):
        self.assertIsNone(parse_access_line("Xray started"))

    def test_online_window(self):
        recent = datetime.now(timezone.utc) - timedelta(seconds=30)
        old = datetime.now(timezone.utc) - timedelta(hours=2)
        self.assertTrue(is_currently_online(recent.isoformat()))
        self.assertFalse(is_currently_online(old.isoformat()))
        self.assertFalse(is_currently_online(None))

    def test_catalog_marks_full_history_unavailable(self):
        unavailable = [row["name"] for row in FIELD_CATALOG if row["available"] == "no"]
        self.assertTrue(any("تاریخچه مرورگر" in name for name in unavailable))
        self.assertTrue(any("آدرس کامل صفحه" in name for name in unavailable))
        self.assertTrue(any("UUID" in name for name in unavailable))

    def test_catalog_lists_recordable_sources(self):
        names = " ".join(row["name"] for row in FIELD_CATALOG)
        self.assertIn("کیف پول", names)
        self.assertIn("آخرین آنلاین", names)
        self.assertIn("User-Agent", names)
        self.assertIn("دامنه یا IP مقصد", names)
        groups = {row["group"] for row in FIELD_CATALOG}
        self.assertEqual(groups, {"ربات / پنل", "Marzban", "Xray", "غیرقابل ثبت"})

    def test_sqlite_user_hides_secrets(self):
        cleaned = sanitize_sqlite_user(
            {
                "id": 9,
                "username": "falcon_1_abcd",
                "status": "active",
                "uuid": "secret-uuid",
                "proxies": {"vless": {"id": "secret"}},
                "subscription_url": "https://example/sub/token",
                "used_traffic": 10,
            }
        )
        self.assertEqual(cleaned["username"], "falcon_1_abcd")
        self.assertNotIn("uuid", cleaned)
        self.assertNotIn("proxies", cleaned)
        self.assertNotIn("subscription_url", cleaned)
        self.assertNotIn("id", cleaned)


class LogsPageTests(TestCase):
    def setUp(self):
        _ensure_unmanaged_tables()
        self.admin = User.objects.create_superuser("logadmin", "a@b.c", "pass")
        self.client.force_login(self.admin)
        BotUser.objects.create(
            user_id=380721617,
            username="cloudtigerl",
            first_name="تست",
            marzban_username="falcon_380721617_cloud",
        )

    def test_logs_list_renders_catalog(self):
        response = self.client.get("/falcon/logs/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "لاگ‌ها")
        self.assertContains(response, "چه اطلاعاتی از کاربر ثبت می‌شود")
        self.assertContains(response, "تاریخچه مرورگر")
        self.assertContains(response, "380721617")

    def test_logs_detail_renders_for_user(self):
        response = self.client.get("/falcon/logs/380721617/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "پروفایل ربات")
        self.assertContains(response, "380721617")
        self.assertNotContains(response, "vless://")

    def test_collect_user_log_omits_secrets(self):
        user = BotUser.objects.get(user_id=380721617)
        snapshot = collect_user_log(user, None)
        blob = str(snapshot)
        self.assertNotIn("vless://", blob)
        self.assertIn("catalog", snapshot)
        self.assertEqual(snapshot["profile"]["user_id"], 380721617)
