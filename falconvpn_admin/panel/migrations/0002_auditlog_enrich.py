from django.db import migrations, models


def add_audit_columns(apps, schema_editor):
    with schema_editor.connection.cursor() as cursor:
        cursor.execute("PRAGMA table_info(panel_auditlog)")
        existing = {row[1] for row in cursor.fetchall()}
        statements = {
            "action_display": "ALTER TABLE panel_auditlog ADD COLUMN action_display varchar(128) NOT NULL DEFAULT ''",
            "subject_type": "ALTER TABLE panel_auditlog ADD COLUMN subject_type varchar(32) NOT NULL DEFAULT ''",
            "subject_description": "ALTER TABLE panel_auditlog ADD COLUMN subject_description varchar(255) NOT NULL DEFAULT ''",
            "ip_address": "ALTER TABLE panel_auditlog ADD COLUMN ip_address varchar(64) NOT NULL DEFAULT ''",
            "user_agent": "ALTER TABLE panel_auditlog ADD COLUMN user_agent varchar(255) NOT NULL DEFAULT ''",
            "url": "ALTER TABLE panel_auditlog ADD COLUMN url varchar(255) NOT NULL DEFAULT ''",
            "method": "ALTER TABLE panel_auditlog ADD COLUMN method varchar(16) NOT NULL DEFAULT ''",
        }
        for name, sql in statements.items():
            if name not in existing:
                cursor.execute(sql)


class Migration(migrations.Migration):

    dependencies = [
        ("panel", "0001_panel_features"),
    ]

    operations = [
        migrations.RunPython(add_audit_columns, migrations.RunPython.noop),
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.AddField(
                    model_name="auditlog",
                    name="action_display",
                    field=models.CharField(blank=True, default="", max_length=128, verbose_name="عنوان عمل"),
                ),
                migrations.AddField(
                    model_name="auditlog",
                    name="subject_type",
                    field=models.CharField(blank=True, default="", max_length=32, verbose_name="نوع هدف"),
                ),
                migrations.AddField(
                    model_name="auditlog",
                    name="subject_description",
                    field=models.CharField(blank=True, default="", max_length=255, verbose_name="شرح هدف"),
                ),
                migrations.AddField(
                    model_name="auditlog",
                    name="ip_address",
                    field=models.CharField(blank=True, default="", max_length=64, verbose_name="آی‌پی"),
                ),
                migrations.AddField(
                    model_name="auditlog",
                    name="user_agent",
                    field=models.CharField(blank=True, default="", max_length=255, verbose_name="مرورگر"),
                ),
                migrations.AddField(
                    model_name="auditlog",
                    name="url",
                    field=models.CharField(blank=True, default="", max_length=255, verbose_name="آدرس"),
                ),
                migrations.AddField(
                    model_name="auditlog",
                    name="method",
                    field=models.CharField(blank=True, default="", max_length=16, verbose_name="متد"),
                ),
            ],
            database_operations=[],
        ),
    ]
