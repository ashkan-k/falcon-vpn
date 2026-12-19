"""مدل‌های مشترک با ربات تلگرام (جداول موجود در MySQL)"""
from __future__ import annotations

from django.db import models


class BotUser(models.Model):
    user_id = models.BigIntegerField(primary_key=True, verbose_name="آیدی تلگرام")
    username = models.CharField(max_length=64, null=True, blank=True, verbose_name="یوزرنیم")
    first_name = models.CharField(max_length=128, null=True, blank=True, verbose_name="نام")
    marzban_username = models.CharField(
        max_length=64, null=True, blank=True, verbose_name="یوزرنیم Marzban"
    )
    created_at = models.DateTimeField(null=True, blank=True, verbose_name="تاریخ عضویت")
    is_admin = models.BooleanField(default=False, verbose_name="ادمین")
    is_banned = models.BooleanField(default=False, verbose_name="مسدود")
    wallet_balance = models.IntegerField(default=0, verbose_name="کیف پول")
    referred_by = models.BigIntegerField(null=True, blank=True, verbose_name="معرف")
    referral_percent = models.IntegerField(null=True, blank=True, verbose_name="درصد دعوت اختصاصی")
    trial_used = models.BooleanField(default=False, verbose_name="تست رایگان استفاده‌شده")

    class Meta:
        managed = False
        db_table = "users"
        verbose_name = "کاربر"
        verbose_name_plural = "کاربران"
        ordering = ["-created_at"]

    def __str__(self):
        name = self.first_name or self.username or str(self.user_id)
        return f"{name} ({self.user_id})"

    @property
    def display_name(self):
        return self.first_name or self.username or str(self.user_id)


class Order(models.Model):
    STATUS_CHOICES = [
        ("pending", "در انتظار پرداخت"),
        ("awaiting_review", "در انتظار بررسی رسید"),
        ("paid", "پرداخت‌شده"),
        ("failed", "رد شده"),
        ("cancelled", "لغو شده"),
    ]

    id = models.AutoField(primary_key=True)
    user_id = models.BigIntegerField(verbose_name="آیدی کاربر", db_index=True)
    plan_name = models.CharField(max_length=64, verbose_name="پلن")
    amount = models.IntegerField(verbose_name="مبلغ (تومان)")
    payment_method = models.CharField(
        max_length=32, null=True, blank=True, verbose_name="روش پرداخت"
    )
    status = models.CharField(
        max_length=32, default="pending", choices=STATUS_CHOICES, verbose_name="وضعیت"
    )
    created_at = models.DateTimeField(null=True, blank=True, verbose_name="تاریخ")
    receipt_file = models.CharField(max_length=255, null=True, blank=True)
    receipt_note = models.TextField(null=True, blank=True)
    admin_note = models.TextField(null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.BigIntegerField(null=True, blank=True, verbose_name="بررسی‌کننده")
    discount_code = models.CharField(max_length=32, null=True, blank=True)
    server_id = models.IntegerField(null=True, blank=True)
    reseller_user_id = models.BigIntegerField(null=True, blank=True)
    referral_user_id = models.BigIntegerField(null=True, blank=True)
    config_name = models.CharField(max_length=64, null=True, blank=True)
    config_names = models.TextField(null=True, blank=True)
    renew_username = models.CharField(max_length=128, null=True, blank=True)
    quantity = models.IntegerField(default=1)
    unit_price = models.IntegerField(null=True, blank=True)
    kind = models.CharField(max_length=16, default="service")
    extra_gb = models.IntegerField(default=0)
    refunded = models.BooleanField(default=False)

    class Meta:
        managed = False
        db_table = "orders"
        verbose_name = "سفارش"
        verbose_name_plural = "سفارش‌ها"
        ordering = ["-created_at"]

    def __str__(self):
        return f"سفارش #{self.id} — {self.plan_display} — {self.amount:,}"

    @property
    def plan_display(self):
        plan = Plan.objects.filter(id=self.plan_name).first()
        if (self.kind or "") == "topup":
            return "💳 افزایش موجودی کیف پول"
        if (self.kind or "") == "volume_topup":
            username = (self.renew_username or "").strip()
            gb = int(self.extra_gb or 0)
            label = f"➕ افزایش حجم {gb} گیگ"
            return f"{label} — {username}" if username else label
        if (self.kind or "") == "trial":
            base = plan.name if plan else "تست رایگان"
            return f"🎁 {base}"
        name = plan.name if plan else self.plan_name
        quantity = int(self.quantity or 1)
        if quantity > 1:
            return f"{name} × {quantity}"
        return name

    @property
    def config_names_list(self) -> list[str]:
        """نام‌های کانفیگ سفارش‌های چندتایی (JSON) برای نمایش در پنل."""
        import json as _json

        raw = (self.config_names or "").strip()
        if raw:
            try:
                values = _json.loads(raw)
            except (TypeError, ValueError):
                values = []
            if isinstance(values, list):
                return [str(value).strip() for value in values if str(value).strip()]
        base = (self.config_name or "").strip()
        return [base] if base else []

    @property
    def has_receipt(self):
        return bool(self.receipt_file)

    @property
    def is_unpaid(self):
        return self.status in {"pending", "awaiting_review"}


class Payment(models.Model):
    id = models.AutoField(primary_key=True)
    order_id = models.IntegerField(verbose_name="شماره سفارش", db_index=True)
    payment_type = models.CharField(max_length=32, verbose_name="نوع پرداخت")
    reference_id = models.CharField(
        max_length=128, null=True, blank=True, verbose_name="کد پیگیری"
    )
    status = models.CharField(max_length=32, default="pending", verbose_name="وضعیت")
    created_at = models.DateTimeField(null=True, blank=True, verbose_name="تاریخ")

    class Meta:
        managed = False
        db_table = "payments"
        verbose_name = "پرداخت"
        verbose_name_plural = "پرداخت‌ها"
        ordering = ["-created_at"]

    def __str__(self):
        return f"پرداخت #{self.id} — سفارش {self.order_id}"


class Plan(models.Model):
    id = models.CharField(max_length=64, primary_key=True, verbose_name="شناسه")
    name = models.CharField(max_length=128, verbose_name="نام نمایشی")
    data_limit_gb = models.IntegerField(verbose_name="حجم (GB)")
    days = models.IntegerField(default=30, verbose_name="مدت (روز)")
    price = models.IntegerField(verbose_name="قیمت (تومان)")
    emoji = models.CharField(max_length=16, default="⚡", verbose_name="ایموجی")
    is_active = models.BooleanField(default=True, verbose_name="فعال")
    sort_order = models.IntegerField(default=0, verbose_name="ترتیب")
    category = models.CharField(max_length=16, default="volume")
    months = models.IntegerField(default=1)
    bot_only = models.BooleanField(default=False)

    class Meta:
        managed = False
        db_table = "plans"
        verbose_name = "پلن"
        verbose_name_plural = "پلن‌ها"
        ordering = ["sort_order", "price"]

    def __str__(self):
        return f"{self.emoji} {self.name}"

    @property
    def kind_label(self) -> str:
        return {
            "unlimited": "🔵 نامحدود",
            "trial": "🎁 تست",
        }.get(self.category or "volume", "🟠 حجمی")

    @property
    def limit_label(self) -> str:
        """برچسب حجم با ارقام فارسی؛ پلن تست حجم واقعی‌اش را از شناسه می‌گیرد."""
        digits = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
        if (self.category or "") == "trial":
            return "۵۰۰ مگابایت" if "500" in (self.id or "") else "۵ گیگابایت"
        if not self.data_limit_gb:
            return "نامحدود"
        return f"{self.data_limit_gb} گیگ".translate(digits)

    def to_marzban_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "data_limit_gb": self.data_limit_gb,
            "days": self.days,
            "price": self.price,
            "emoji": self.emoji or "⚡",
        }

    @classmethod
    def get_dict(cls, plan_id: str) -> dict | None:
        plan = cls.objects.filter(id=plan_id).first()
        return plan.to_marzban_dict() if plan else None


class BotSetting(models.Model):
    key = models.CharField(max_length=64, primary_key=True, verbose_name="کلید")
    value = models.TextField(blank=True, default="", verbose_name="مقدار")
    updated_at = models.CharField(max_length=32, null=True, blank=True)

    class Meta:
        managed = False
        db_table = "bot_settings"
        verbose_name = "تنظیم ربات"
        verbose_name_plural = "تنظیمات ربات"

    def __str__(self):
        return self.key

    @classmethod
    def get(cls, key: str, default: str = "") -> str:
        row = cls.objects.filter(key=key).first()
        return row.value if row else default

    @classmethod
    def get_many(cls, keys: list[str], defaults: dict | None = None) -> dict[str, str]:
        defaults = defaults or {}
        result = {k: defaults.get(k, "") for k in keys}
        for row in cls.objects.filter(key__in=keys):
            result[row.key] = row.value
        return result

    @classmethod
    def put(cls, key: str, value: str) -> None:
        from django.utils import timezone

        obj, _ = cls.objects.update_or_create(
            key=key,
            defaults={
                "value": value,
                "updated_at": timezone.now().strftime("%Y-%m-%d %H:%M:%S"),
            },
        )
        return obj

    @classmethod
    def put_many(cls, data: dict[str, str]) -> None:
        for key, value in data.items():
            cls.put(key, str(value))


class PaymentCard(models.Model):
    id = models.AutoField(primary_key=True)
    number = models.CharField(max_length=32, verbose_name="شماره کارت")
    holder = models.CharField(max_length=128, blank=True, default="", verbose_name="صاحب کارت")
    bank = models.CharField(max_length=128, blank=True, default="", verbose_name="نام بانک")
    is_active = models.BooleanField(default=True, verbose_name="فعال")
    sort_order = models.IntegerField(default=0, verbose_name="ترتیب")
    created_at = models.CharField(max_length=32, null=True, blank=True)

    class Meta:
        managed = False
        db_table = "payment_cards"
        verbose_name = "کارت بانکی"
        verbose_name_plural = "کارت‌های بانکی"
        ordering = ["sort_order", "id"]

    def __str__(self):
        return self.display_number

    @property
    def display_number(self) -> str:
        from .payment_cards import format_card_number

        return format_card_number(self.number)


class DiscountCode(models.Model):
    code = models.CharField(max_length=32, unique=True, verbose_name="کد")
    kind = models.CharField(max_length=16, default="percent", verbose_name="نوع")
    amount = models.IntegerField(default=0, verbose_name="مقدار")
    max_uses = models.IntegerField(default=0, verbose_name="سقف استفاده")
    used_count = models.IntegerField(default=0, verbose_name="استفاده‌شده")
    active = models.BooleanField(default=True, verbose_name="فعال")
    expires_at = models.DateTimeField(null=True, blank=True, verbose_name="انقضا")
    note = models.CharField(max_length=200, blank=True, default="")

    class Meta:
        db_table = "panel_discountcode"
        verbose_name = "کد تخفیف"


class Invoice(models.Model):
    order_id = models.IntegerField(unique=True)
    number = models.CharField(max_length=32, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "panel_invoice"


class Refund(models.Model):
    order_id = models.IntegerField(db_index=True)
    amount = models.IntegerField()
    reason = models.TextField(blank=True, default="")
    admin_name = models.CharField(max_length=64, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "panel_refund"


class Ticket(models.Model):
    user_id = models.BigIntegerField(db_index=True)
    subject = models.CharField(max_length=200, default="پشتیبانی")
    status = models.CharField(max_length=16, default="open")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "panel_ticket"
        ordering = ["-updated_at"]


class TicketMessage(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="messages")
    sender = models.CharField(max_length=16)
    admin_name = models.CharField(max_length=64, blank=True, default="")
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "panel_ticketmessage"
        ordering = ["created_at"]


class UserNote(models.Model):
    user_id = models.BigIntegerField(db_index=True)
    admin_name = models.CharField(max_length=64, blank=True, default="")
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "panel_usernote"
        ordering = ["-created_at"]


class UserTag(models.Model):
    user_id = models.BigIntegerField()
    tag = models.CharField(max_length=32)

    class Meta:
        db_table = "panel_usertag"
        unique_together = ("user_id", "tag")


class AuditLog(models.Model):
    admin_name = models.CharField(max_length=64, verbose_name="ادمین")
    action = models.CharField(max_length=64, verbose_name="عمل")
    action_display = models.CharField(max_length=128, blank=True, default="", verbose_name="عنوان عمل")
    target = models.CharField(max_length=128, blank=True, default="", verbose_name="هدف")
    subject_type = models.CharField(max_length=32, blank=True, default="", verbose_name="نوع هدف")
    subject_description = models.CharField(max_length=255, blank=True, default="", verbose_name="شرح هدف")
    detail = models.TextField(blank=True, default="", verbose_name="جزئیات")
    ip_address = models.CharField(max_length=64, blank=True, default="", verbose_name="آی‌پی")
    user_agent = models.CharField(max_length=255, blank=True, default="", verbose_name="مرورگر")
    url = models.CharField(max_length=255, blank=True, default="", verbose_name="آدرس")
    method = models.CharField(max_length=16, blank=True, default="", verbose_name="متد")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="زمان")

    class Meta:
        db_table = "panel_auditlog"
        ordering = ["-created_at"]
        verbose_name = "لاگ فعالیت"
        verbose_name_plural = "گزارش فعالیت"

    @property
    def display_action(self) -> str:
        if self.action_display:
            return self.action_display
        from .labels import action_label

        return action_label(self.action)


class Reseller(models.Model):
    user_id = models.BigIntegerField(unique=True)
    name = models.CharField(max_length=128)
    balance = models.IntegerField(default=0)
    active = models.BooleanField(default=True)

    class Meta:
        db_table = "panel_reseller"


class ResellerPrice(models.Model):
    reseller = models.ForeignKey(Reseller, on_delete=models.CASCADE, related_name="prices")
    plan_id = models.CharField(max_length=64)
    price = models.IntegerField()

    class Meta:
        db_table = "panel_resellerprice"
        unique_together = ("reseller", "plan_id")


class VpnServer(models.Model):
    name = models.CharField(max_length=64)
    location = models.CharField(max_length=64)
    api_url = models.CharField(max_length=255)
    username = models.CharField(max_length=64)
    password = models.CharField(max_length=128)
    inbound_tag = models.CharField(max_length=64, default="VLESS_REALITY_443")
    is_default = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "panel_vpnserver"


class AlertLog(models.Model):
    user_id = models.BigIntegerField()
    kind = models.CharField(max_length=32)
    sent_on = models.CharField(max_length=10)
    cycle_key = models.CharField(max_length=64, blank=True, default="")

    class Meta:
        db_table = "panel_alertlog"
        unique_together = ("user_id", "kind", "cycle_key", "sent_on")


class AccountingExpense(models.Model):
    CATEGORY_CHOICES = [
        ("server", "سرور و زیرساخت"),
        ("domain", "دامنه و هاست"),
        ("ads", "تبلیغات"),
        ("gateway", "کارمزد درگاه"),
        ("refund_cash", "بازگشت وجه نقد"),
        ("other", "سایر"),
    ]
    PAYER_CHOICES = [
        ("pool", "صندوق مشترک"),
        ("a", "شریک اول"),
        ("b", "شریک دوم"),
    ]

    title = models.CharField(max_length=160, verbose_name="عنوان")
    category = models.CharField(max_length=32, choices=CATEGORY_CHOICES, default="other", verbose_name="دسته")
    amount = models.IntegerField(verbose_name="مبلغ (تومان)")
    paid_by = models.CharField(max_length=8, choices=PAYER_CHOICES, default="pool", verbose_name="پرداخت از")
    note = models.CharField(max_length=255, blank=True, default="", verbose_name="یادداشت")
    spent_on = models.DateField(verbose_name="تاریخ")
    created_by = models.CharField(max_length=64, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "panel_accountingexpense"
        ordering = ["-spent_on", "-id"]
        verbose_name = "هزینه"
        verbose_name_plural = "هزینه‌ها"


class AccountingWithdrawal(models.Model):
    PARTNER_CHOICES = [
        ("a", "شریک اول"),
        ("b", "شریک دوم"),
    ]

    partner = models.CharField(max_length=8, choices=PARTNER_CHOICES, verbose_name="شریک")
    amount = models.IntegerField(verbose_name="مبلغ (تومان)")
    note = models.CharField(max_length=255, blank=True, default="", verbose_name="یادداشت")
    taken_on = models.DateField(verbose_name="تاریخ")
    created_by = models.CharField(max_length=64, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "panel_accountingwithdrawal"
        ordering = ["-taken_on", "-id"]
        verbose_name = "برداشت"
        verbose_name_plural = "برداشت‌ها"


class AccountingSkip(models.Model):
    """سفارشی که نباید در درآمد حسابداری و سهم شرکا بیاید."""

    order_id = models.IntegerField(unique=True, verbose_name="سفارش")
    created_by = models.CharField(max_length=64, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "panel_accountingskip"
        verbose_name = "خروج از حسابداری"
        verbose_name_plural = "خروج از حسابداری"


class HealthBeat(models.Model):
    name = models.CharField(max_length=32, unique=True)
    ok = models.BooleanField(default=True)
    detail = models.CharField(max_length=255, blank=True, default="")
    checked_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "panel_healthbeat"


class OutboundMessageBatch(models.Model):
    """یک ارسال همگانی یا گروهی از پنل/ربات."""

    KIND_CHOICES = [
        ("broadcast", "ارسال همگانی"),
        ("direct", "پیام مستقیم"),
        ("ticket", "پاسخ تیکت"),
        ("order", "اعلان سفارش"),
        ("system", "سیستمی"),
        ("other", "سایر"),
    ]

    kind = models.CharField(max_length=32, choices=KIND_CHOICES, default="broadcast")
    audience = models.CharField(max_length=64, blank=True, default="")
    actor = models.CharField(max_length=64, blank=True, default="")
    text = models.TextField(blank=True, default="")
    total = models.IntegerField(default=0)
    sent = models.IntegerField(default=0)
    failed = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "panel_outbound_batch"
        ordering = ["-created_at"]


class MarketingCampaign(models.Model):
    """لینک ردیابی منبع ورود: t.me/<bot>?start=src_<code>"""

    CHANNEL_CHOICES = [
        ("telegram_channel", "کانال / گروه تلگرام"),
        ("telegram_ads", "تبلیغات تلگرام"),
        ("google", "گوگل (جستجو و سئو)"),
        ("google_ads", "تبلیغات گوگل"),
        ("instagram", "اینستاگرام"),
        ("youtube", "یوتیوب"),
        ("website", "وب‌سایت"),
        ("influencer", "اینفلوئنسر / پیج تبلیغاتی"),
        ("sms", "پیامک"),
        ("other", "سایر"),
    ]

    code = models.CharField(max_length=40, unique=True)
    title = models.CharField(max_length=120)
    channel = models.CharField(max_length=32, choices=CHANNEL_CHOICES, default="other")
    note = models.CharField(max_length=255, blank=True, default="")
    is_active = models.BooleanField(default=True)
    created_by = models.CharField(max_length=64, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "panel_marketing_campaign"
        ordering = ["-created_at"]


class OutboundMessageLog(models.Model):
    """لاگ هر پیام خروجی به یک کاربر تلگرام."""

    batch = models.ForeignKey(
        OutboundMessageBatch,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="deliveries",
    )
    user_id = models.BigIntegerField()
    kind = models.CharField(max_length=32, default="direct")
    actor = models.CharField(max_length=64, blank=True, default="")
    status = models.CharField(max_length=16, default="ok")  # ok | fail
    error = models.CharField(max_length=512, blank=True, default="")
    text_preview = models.CharField(max_length=240, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "panel_outbound_log"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user_id", "-created_at"]),
            models.Index(fields=["status", "-created_at"]),
            models.Index(fields=["batch", "status"]),
        ]
