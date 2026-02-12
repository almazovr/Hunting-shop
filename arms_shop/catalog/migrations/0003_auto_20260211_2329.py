from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ('catalog', '0001_initial'),
    ]

    operations = [

        migrations.RunSQL(
            sql="""
                
                CREATE OR REPLACE FUNCTION validate_cartitem_quantity()
                RETURNS TRIGGER AS $$
                BEGIN
                    
                    IF NEW.quantity < 1 THEN
                        RAISE EXCEPTION 'Количество товара не может быть меньше 1 шт.';
                    END IF;

                    
                    IF NEW.quantity > 10 THEN
                        RAISE EXCEPTION 'Максимальное количество одного товара в корзине — 10 шт.';
                    END IF;

                    
                    RETURN NEW;
                END;
                $$ LANGUAGE plpgsql;

                
                CREATE TRIGGER cartitem_quantity_validation_trigger
                BEFORE INSERT OR UPDATE ON catalog_cartitem
                FOR EACH ROW
                EXECUTE FUNCTION validate_cartitem_quantity();
            """,
            reverse_sql="""
                
                DROP TRIGGER IF EXISTS cartitem_quantity_validation_trigger ON catalog_cartitem;

                
                DROP FUNCTION IF EXISTS validate_cartitem_quantity();
            """,
        ),
    ]