# Generated migration with raw SQL equivalents
from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ('catalog', '0004_merge_0002_auto_20260211_2326_0003_auto_20260211_2329'),
    ]

    operations = [
        # 1. Пересчитать сумму заказов
        migrations.RunSQL(
            sql="""
                UPDATE catalog_order 
                SET total_amount = (
                    SELECT COALESCE(SUM(
                        CASE 
                            WHEN price_at_time IS NULL THEN 0 
                            ELSE price_at_time 
                        END * quantity
                    ), 0)
                    FROM catalog_orderitem 
                    WHERE catalog_orderitem.order_id = catalog_order.id
                );
            """,

        ),

        # 2. Обновить названия и бренды товаров в элементах заказа
        migrations.RunSQL(
            sql="""
                UPDATE catalog_orderitem 
                SET 
                    product_name = catalog_product.name,
                    product_brand = catalog_product.brand
                FROM catalog_product 
                WHERE catalog_orderitem.product_id = catalog_product.id;
            """,

        ),

        # 3. Создать профили пользователей  и корзины
        migrations.RunSQL(
            sql="""
                INSERT INTO catalog_userprofile (user_id, middle_name, gender, birth_date, phone, address, avatar)
                SELECT 
                    auth_user.id, 
                    '', 
                    '', 
                    NULL, 
                    '', 
                    '', 
                    ''
                FROM auth_user
                LEFT JOIN catalog_userprofile ON auth_user.id = catalog_userprofile.user_id
                WHERE catalog_userprofile.user_id IS NULL;
            """,

        ),


    ]