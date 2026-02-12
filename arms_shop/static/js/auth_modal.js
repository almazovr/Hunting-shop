from django.db import migrations

class Migration(migrations.Migration):

    dependencies = [
        ('catalog', '0001_initial'),
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.RunSQL(
            sql="""
            DELETE FROM auth_user
            WHERE id NOT IN (
                SELECT MIN(id) 
                FROM auth_user 
                WHERE email != ''
                GROUP BY email
            ) AND email != '';

            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM pg_constraint 
                    WHERE conname = 'auth_user_email_unique'
                ) THEN
                    ALTER TABLE auth_user 
                    ADD CONSTRAINT auth_user_email_unique 
                    UNIQUE (email) 
                    WHERE email != '';
                END IF;
            END $$;
            """,
            reverse_sql="""
            ALTER TABLE auth_user 
            DROP CONSTRAINT IF EXISTS auth_user_email_unique;
            """
        ),
    ]