from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("panel", "0003_accounting"),
    ]

    operations = [
        migrations.CreateModel(
            name="AccountingSkip",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("order_id", models.IntegerField(unique=True, verbose_name="سفارش")),
                ("created_by", models.CharField(blank=True, default="", max_length=64)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={
                "verbose_name": "خروج از حسابداری",
                "verbose_name_plural": "خروج از حسابداری",
                "db_table": "panel_accountingskip",
            },
        ),
    ]
