from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
        ('catalog', '0001_initial'),
    ]

    operations = [

        migrations.RunSQL(
            sql="""
                ALTER TABLE auth_user 
                ADD CONSTRAINT check_username_valid 
                CHECK (
                    LENGTH(username) >= 3 
                    AND username ~ '^[a-zA-Z0-9_]+$'
                    AND username NOT ILIKE 'admin'
                    AND username NOT ILIKE 'test'
                );

                ALTER TABLE auth_user 
                ADD CONSTRAINT check_email_valid 
                CHECK (
                    email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$'
                    AND email NOT ILIKE '%@example.com'
                );
            """,
            reverse_sql="""
                ALTER TABLE auth_user 
                DROP CONSTRAINT IF EXISTS check_username_valid;

                ALTER TABLE auth_user 
                DROP CONSTRAINT IF EXISTS check_email_valid;
            """,
        ),
    ]