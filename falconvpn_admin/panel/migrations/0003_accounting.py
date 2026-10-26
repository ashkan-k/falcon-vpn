from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("panel", "0002_auditlog_enrich"),
    ]

    operations = [
        migrations.CreateModel(
            name="AccountingExpense",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=160, verbose_name="عنوان")),
                ("category", models.CharField(choices=[("server", "سرور و زیرساخت"), ("domain", "دامنه و هاست"), ("ads", "تبلیغات"), ("gateway", "کارمزد درگاه"), ("refund_cash", "بازگشت وجه نقد"), ("other", "سایر")], default="other", max_length=32, verbose_name="دسته")),
                ("amount", models.IntegerField(verbose_name="مبلغ (تومان)")),
                ("paid_by", models.CharField(choices=[("pool", "صندوق مشترک"), ("a", "شریک اول"), ("b", "شریک دوم")], default="pool", max_length=8, verbose_name="پرداخت از")),
                ("note", models.CharField(blank=True, default="", max_length=255, verbose_name="یادداشت")),
                ("spent_on", models.DateField(verbose_name="تاریخ")),
                ("created_by", models.CharField(blank=True, default="", max_length=64)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={
                "verbose_name": "هزینه",
                "verbose_name_plural": "هزینه‌ها",
                "db_table": "panel_accountingexpense",
                "ordering": ["-spent_on", "-id"],
            },
        ),
        migrations.CreateModel(
            name="AccountingWithdrawal",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("partner", models.CharField(choices=[("a", "شریک اول"), ("b", "شریک دوم")], max_length=8, verbose_name="شریک")),
                ("amount", models.IntegerField(verbose_name="مبلغ (تومان)")),
                ("note", models.CharField(blank=True, default="", max_length=255, verbose_name="یادداشت")),
                ("taken_on", models.DateField(verbose_name="تاریخ")),
                ("created_by", models.CharField(blank=True, default="", max_length=64)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={
                "verbose_name": "برداشت",
                "verbose_name_plural": "برداشت‌ها",
                "db_table": "panel_accountingwithdrawal",
                "ordering": ["-taken_on", "-id"],
            },
        ),
    ]
