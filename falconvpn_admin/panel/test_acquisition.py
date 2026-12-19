"""صفحهٔ «منابع ورود کاربران»: دسترسی، آمار، لینک کمپین و جزئیات کاربر."""
from __future__ import annotations

from django.contrib.auth.models import Group, User
from django.db import connection
from django.test import TestCase
from django.urls import reverse

from panel import acquisition
from panel.models import AuditLog, BotSetting, BotUser, MarketingCampaign, Order, Payment, PaymentCard, Plan

UNMANAGED = [BotUser, Order, Payment, Plan, BotSetting, PaymentCard]


def _create_shared_tables() -> None:
    existing = set(connection.introspection.table_names())
    with connection.schema_editor() as editor:
        for model in UNMANAGED:
            if model._meta.db_table not in existing:
                editor.create_model(model)


def add_user(uid: int, days_ago: int = 0, kind: str | None = None, code: str | None = None,
             referrer: int | None = None, payload: str | None = None, name: str = "") -> None:
    with connection.cursor() as cur:
        cur.execute(
            "INSERT INTO users (user_id, username, first_name, created_at, is_admin, is_banned, wallet_balance, trial_used) "
            "VALUES (%s, %s, %s, datetime('now','localtime', %s), 0, 0, 0, 0)",
            [uid, f"u{uid}", name or f"User{uid}", f"-{days_ago} days"],
        )
        if kind:
            cur.execute(
                "INSERT INTO user_acquisition (user_id, source_kind, campaign_code, referrer_id, start_payload) "
                "VALUES (%s, %s, %s, %s, %s)",
                [uid, kind, code, referrer, payload],
            )


def add_event(uid: int, kind: str, code: str | None, is_new: bool, days_ago: int = 0) -> None:
    with connection.cursor() as cur:
        cur.execute(
            "INSERT INTO start_events (user_id, source_kind, campaign_code, start_payload, is_new_user, created_at) "
            "VALUES (%s, %s, %s, %s, %s, datetime('now','localtime', %s))",
            [uid, kind, code, f"src_{code}" if code else None, 1 if is_new else 0, f"-{days_ago} days"],
        )


def add_order(uid: int, amount: int, status: str = "paid") -> None:
    Order.objects.create(user_id=uid, plan_name="plan_10g", amount=amount, status=status)


class AcquisitionBase(TestCase):
    @classmethod
    def setUpClass(cls):
        _create_shared_tables()
        super().setUpClass()

    def setUp(self):
        acquisition.ensure_acquisition_schema()
        self.manager = User.objects.create_user("boss", password="x", is_staff=True, is_superuser=True)
        self.client.force_login(self.manager)


class AccessTests(AcquisitionBase):
    def test_anonymous_redirects_to_login(self):
        self.client.logout()
        resp = self.client.get(reverse("panel:acquisition"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/login/", resp["Location"])

    def test_support_staff_is_blocked(self):
        support = User.objects.create_user("sup", password="x", is_staff=True)
        support.groups.add(Group.objects.get_or_create(name="support")[0])
        self.client.force_login(support)
        resp = self.client.get(reverse("panel:acquisition"))
        self.assertRedirects(resp, reverse("panel:dashboard"), fetch_redirect_response=False)
        self.assertEqual(self.client.post(reverse("panel:campaign_create"), {"title": "x", "code": "abc"}).status_code, 302)
        self.assertFalse(MarketingCampaign.objects.exists())

    def test_manager_sees_page_and_nav_link(self):
        resp = self.client.get(reverse("panel:acquisition"))
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode()
        self.assertIn("منابع ورود کاربران", html)
        self.assertIn('href="/falcon/acquisition/"', html)
        self.assertIn("هنوز لینک ردیابی نساخته‌اید.", html)

    def test_nav_link_on_other_pages_for_manager_only(self):
        html = self.client.get(reverse("panel:dashboard")).content.decode()
        self.assertIn('href="/falcon/acquisition/"', html)
        support = User.objects.create_user("sup2", password="x", is_staff=True)
        support.groups.add(Group.objects.get_or_create(name="support")[0])
        self.client.force_login(support)
        html = self.client.get(reverse("panel:dashboard")).content.decode()
        self.assertNotIn('href="/falcon/acquisition/"', html)


class ReportTests(AcquisitionBase):
    def setUp(self):
        super().setUp()
        MarketingCampaign.objects.create(code="google", title="سئو گوگل", channel="google")
        MarketingCampaign.objects.create(code="insta_story", title="استوری اینستا", channel="instagram")
        MarketingCampaign.objects.create(code="tg_ads", title="تبلیغ تلگرام", channel="telegram_ads")
        # گوگل: ۴ کاربر، ۲ خریدار
        for uid in (101, 102, 103, 104):
            add_user(uid, 1, "campaign", "google", payload="src_google")
            add_event(uid, "campaign", "google", True, 1)
        add_order(101, 90_000)
        add_order(101, 30_000)
        add_order(102, 60_000)
        add_order(103, 45_000, status="pending")  # پرداخت‌نشده حساب نشود
        add_order(104, 0)  # تست رایگان حساب نشود
        # اینستاگرام: ۲ کاربر، یک خریدار
        add_user(201, 2, "campaign", "insta_story")
        add_user(202, 3, "campaign", "insta_story")
        add_event(201, "campaign", "insta_story", True, 2)
        add_event(202, "campaign", "insta_story", True, 3)
        add_order(202, 150_000)
        # کلیک کاربر قدیمی روی لینک گوگل (بازگشتی)
        add_user(900, 200, name="Legacy")
        add_event(900, "campaign", "google", False, 0)
        # دعوت / مستقیم / هدیه / نامعتبر / کد تعریف‌نشده
        add_user(301, 0, "referral", referrer=101, payload="ref_101")
        add_user(302, 0, "direct")
        add_user(303, 4, "direct")
        add_user(304, 5, "other", payload="12")
        add_user(305, 1, "campaign", "partner_x", payload="src_partner_x")
        add_event(305, "campaign", "partner_x", True, 1)
        # قدیمی‌تر از ۳۰ روز
        add_user(401, 45, "campaign", "google")
        add_order(401, 500_000)
        # کاربر قبل از ردیابی در همین بازه
        add_user(501, 6)

    def source(self, report, key):
        return next(r for r in report["sources"] if r["key"] == key)

    def test_thirty_day_breakdown(self):
        r = acquisition.build_report(30)
        self.assertEqual(r["total"], 12)
        self.assertEqual(r["legacy"], 1)
        self.assertEqual(r["tracked"], 11)
        google = self.source(r, "google")
        self.assertEqual((google["users"], google["buyers"], google["revenue"]), (4, 2, 180_000))
        self.assertEqual(google["conversion"], 50.0)
        insta = self.source(r, "instagram")
        self.assertEqual((insta["users"], insta["buyers"], insta["revenue"]), (2, 1, 150_000))
        self.assertEqual(self.source(r, "direct")["users"], 2)
        self.assertEqual(self.source(r, "referral")["users"], 1)
        self.assertEqual(self.source(r, "invalid")["users"], 1)
        self.assertEqual(self.source(r, "unknown_campaign")["users"], 1)
        self.assertEqual(r["top_source"]["key"], "google")
        self.assertEqual(r["buyers"], 3)
        self.assertEqual(r["revenue"], 330_000)
        self.assertAlmostEqual(sum(s["share"] for s in r["sources"]), 100.0, delta=0.5)

    def test_period_filters(self):
        self.assertEqual(acquisition.build_report(1)["total"], 2)  # امروز: 301, 302
        self.assertEqual(acquisition.build_report(7)["total"], 12)
        all_time = acquisition.build_report(0)
        self.assertEqual(all_time["total"], 14)
        self.assertEqual(self.source(all_time, "google")["users"], 5)
        self.assertEqual(self.source(all_time, "google")["revenue"], 680_000)

    def test_campaign_rows(self):
        rows = {row["code"]: row for row in acquisition.build_report(30)["campaigns"]}
        self.assertEqual(rows["google"]["users"], 4)
        self.assertEqual(rows["google"]["clicks"], 5)
        self.assertEqual(rows["google"]["returning"], 1)
        self.assertEqual(rows["google"]["link"], "https://t.me/FalconVPNs_bot?start=src_google")
        self.assertEqual(rows["tg_ads"]["users"], 0, "کمپین بدون کاربر هم نمایش داده شود")
        self.assertIsNone(rows["partner_x"]["campaign"], "کد تعریف‌نشده جدا دیده شود")
        self.assertEqual(rows["partner_x"]["users"], 1)
        ordered = [row["code"] for row in acquisition.build_report(30)["campaigns"]]
        self.assertEqual(ordered[-1], "partner_x", "کدهای تعریف‌نشده آخر جدول")

    def test_daily_rows(self):
        daily = acquisition.build_report(7)["daily"]
        self.assertEqual(sum(d["total"] for d in daily), 12)
        self.assertEqual([d["day"] for d in daily], sorted((d["day"] for d in daily), reverse=True))
        peak_day = max(daily, key=lambda d: d["total"])
        self.assertAlmostEqual(sum(s["width"] for s in peak_day["segments"]), 100.0, delta=0.3)

    def test_recent_filter_by_source(self):
        recent = acquisition.build_report(30, "google")["recent"]
        self.assertEqual({row["user_id"] for row in recent}, {101, 102, 103, 104})
        self.assertTrue(all(row["campaign_title"] == "سئو گوگل" for row in recent))
        by_id = {row["user_id"]: row for row in recent}
        self.assertEqual((by_id[101]["revenue"], by_id[101]["paid_orders"]), (120_000, 2))

    def test_page_renders_everything(self):
        html = self.client.get(reverse("panel:acquisition"), {"days": 30}).content.decode()
        for text in ("سئو گوگل", "استوری اینستا", "تبلیغ تلگرام", "partner_x", "قبل از فعال‌سازی ردیابی",
                     "https://t.me/FalconVPNs_bot?start=src_insta_story", "js-copy", "دعوت دوستان"):
            self.assertIn(text, html)

    def test_page_source_filter_and_bad_params(self):
        html = self.client.get(reverse("panel:acquisition"), {"days": 30, "source": "instagram"}).content.decode()
        self.assertIn("کاربران جدید — اینستاگرام", html)
        self.assertIn("User201", html)
        self.assertNotIn("User101", html)
        resp = self.client.get(reverse("panel:acquisition"), {"days": "abc", "source": "<script>"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context["days"], 30)
        self.assertEqual(resp.context["report"]["source_filter"], "")

    def test_deleted_campaign_users_become_unknown(self):
        MarketingCampaign.objects.filter(code="insta_story").delete()
        r = acquisition.build_report(30)
        self.assertFalse(any(s["key"] == "instagram" for s in r["sources"]))
        self.assertEqual(self.source(r, "unknown_campaign")["users"], 3)

    def test_user_detail_shows_source(self):
        html = self.client.get(reverse("panel:user_detail", args=[201])).content.decode()
        self.assertIn("منبع ورود", html)
        self.assertIn("اینستاگرام", html)
        self.assertIn("استوری اینستا", html)
        html = self.client.get(reverse("panel:user_detail", args=[501])).content.decode()
        self.assertIn("قبل از فعال‌سازی ردیابی", html)


class CampaignCrudTests(AcquisitionBase):
    def post(self, **data):
        return self.client.post(reverse("panel:campaign_create"), data, follow=True)

    def test_create_valid_campaign(self):
        resp = self.post(title="استوری دی", code="Insta_Story", channel="instagram", note="۱۰ دی", days="7")
        camp = MarketingCampaign.objects.get()
        self.assertEqual((camp.code, camp.channel, camp.created_by), ("insta_story", "instagram", "boss"))
        self.assertIn("https://t.me/FalconVPNs_bot?start=src_insta_story", resp.content.decode())
        self.assertEqual(resp.redirect_chain[-1][0], "/falcon/acquisition/?days=7")
        self.assertTrue(AuditLog.objects.filter(action="campaign_create").exists())

    def test_src_prefix_is_stripped(self):
        self.post(title="t", code="src_google", channel="google")
        self.assertEqual(MarketingCampaign.objects.get().code, "google")

    def test_invalid_inputs(self):
        for code in ("", "a", "9google", "گوگل", "has space", "bad$", "x" * 41, "ref", "gift5_x", "admin"):
            resp = self.post(title="t", code=code, channel="google")
            self.assertEqual(resp.status_code, 200)
            self.assertFalse(MarketingCampaign.objects.exists(), code)
        self.post(title="", code="google", channel="google")
        self.assertFalse(MarketingCampaign.objects.exists())

    def test_duplicate_and_unknown_channel(self):
        self.post(title="a", code="google", channel="not-a-channel")
        self.assertEqual(MarketingCampaign.objects.get().channel, "other")
        resp = self.post(title="b", code="google", channel="google")
        self.assertIn("از قبل وجود دارد", resp.content.decode())
        self.assertEqual(MarketingCampaign.objects.count(), 1)

    def test_toggle_and_delete(self):
        camp = MarketingCampaign.objects.create(code="sms_jan", title="پیامک", channel="sms")
        self.assertEqual(self.client.get(reverse("panel:campaign_toggle", args=[camp.id])).status_code, 405)
        self.client.post(reverse("panel:campaign_toggle", args=[camp.id]))
        camp.refresh_from_db()
        self.assertFalse(camp.is_active)
        self.assertIn("بایگانی", self.client.get(reverse("panel:acquisition")).content.decode())
        self.client.post(reverse("panel:campaign_toggle", args=[camp.id]))
        camp.refresh_from_db()
        self.assertTrue(camp.is_active)
        self.assertEqual(self.client.get(reverse("panel:campaign_delete", args=[camp.id])).status_code, 405)
        self.client.post(reverse("panel:campaign_delete", args=[camp.id]))
        self.assertFalse(MarketingCampaign.objects.exists())
        self.assertEqual(self.client.post(reverse("panel:campaign_delete", args=[camp.id])).status_code, 404)


class SchemaTests(AcquisitionBase):
    def test_page_works_before_bot_created_tables(self):
        with connection.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS user_acquisition")
            cur.execute("DROP TABLE IF EXISTS start_events")
        add_user(777, 0)
        resp = self.client.get(reverse("panel:acquisition"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context["report"]["legacy"], 1)
