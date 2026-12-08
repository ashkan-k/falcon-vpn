from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("panel", "0006_alertlog_cycle_key"),
    ]

    operations = [
        migrations.CreateModel(
            name="OutboundMessageBatch",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("kind", models.CharField(choices=[("broadcast", "ارسال همگانی"), ("direct", "پیام مستقیم"), ("ticket", "پاسخ تیکت"), ("order", "اعلان سفارش"), ("system", "سیستمی"), ("other", "سایر")], default="broadcast", max_length=32)),
                ("audience", models.CharField(blank=True, default="", max_length=64)),
                ("actor", models.CharField(blank=True, default="", max_length=64)),
                ("text", models.TextField(blank=True, default="")),
                ("total", models.IntegerField(default=0)),
                ("sent", models.IntegerField(default=0)),
                ("failed", models.IntegerField(default=0)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={
                "db_table": "panel_outbound_batch",
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="OutboundMessageLog",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("user_id", models.BigIntegerField()),
                ("kind", models.CharField(default="direct", max_length=32)),
                ("actor", models.CharField(blank=True, default="", max_length=64)),
                ("status", models.CharField(default="ok", max_length=16)),
                ("error", models.CharField(blank=True, default="", max_length=512)),
                ("text_preview", models.CharField(blank=True, default="", max_length=240)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "batch",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="deliveries",
                        to="panel.outboundmessagebatch",
                    ),
                ),
            ],
            options={
                "db_table": "panel_outbound_log",
                "ordering": ["-created_at"],
            },
        ),
        migrations.AddIndex(
            model_name="outboundmessagelog",
            index=models.Index(fields=["user_id", "-created_at"], name="panel_outbo_user_id_8f0c1a_idx"),
        ),
        migrations.AddIndex(
            model_name="outboundmessagelog",
            index=models.Index(fields=["status", "-created_at"], name="panel_outbo_status_6b2d4e_idx"),
        ),
        migrations.AddIndex(
            model_name="outboundmessagelog",
            index=models.Index(fields=["batch", "status"], name="panel_outbo_batch_i_3c9a12_idx"),
        ),
    ]
