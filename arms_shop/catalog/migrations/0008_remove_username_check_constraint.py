# catalog/migrations/XXXX_remove_username_check_constraint.py

from django.db import migrations

class Migration(migrations.Migration):
    dependencies = [
        ('catalog', '0001_initial'),  # или последняя применённая миграция
    ]

    operations = [
        migrations.RunSQL(
            sql="ALTER TABLE auth_user DROP CONSTRAINT IF EXISTS check_username_valid;",
            reverse_sql="SELECT 1;"  # Невозможно восстановить ограничение автоматически
        ),
    ]