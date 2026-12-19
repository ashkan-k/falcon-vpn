from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("panel", "0007_outbound_message_logs"),
    ]

    operations = [
        migrations.CreateModel(
            name="MarketingCampaign",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("code", models.CharField(max_length=40, unique=True)),
                ("title", models.CharField(max_length=120)),
                (
                    "channel",
                    models.CharField(
                        choices=[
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
                        ],
                        default="other",
                        max_length=32,
                    ),
                ),
                ("note", models.CharField(blank=True, default="", max_length=255)),
                ("is_active", models.BooleanField(default=True)),
                ("created_by", models.CharField(blank=True, default="", max_length=64)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={
                "db_table": "panel_marketing_campaign",
                "ordering": ["-created_at"],
            },
        ),
    ]
