# setup_permissions.py
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from catalog.models import Product, Review, Order


def setup_manager_permissions():
    # Создаем группу "Менеджеры"
    manager_group, created = Group.objects.get_or_create(name='Менеджеры')

    # Получаем content types для моделей
    product_content_type = ContentType.objects.get_for_model(Product)
    review_content_type = ContentType.objects.get_for_model(Review)
    order_content_type = ContentType.objects.get_for_model(Order)

    # Права для товаров (добавление, изменение, удаление)
    product_permissions = Permission.objects.filter(
        content_type=product_content_type,
        codename__in=['add_product', 'change_product', 'delete_product']
    )

    # Права для отзывов (удаление)
    review_permissions = Permission.objects.filter(
        content_type=review_content_type,
        codename='delete_review'
    )

    # Права для заказов (изменение статуса = изменение заказа)
    order_permissions = Permission.objects.filter(
        content_type=order_content_type,
        codename='change_order'
    )

    # Назначаем права группе
    all_permissions = list(product_permissions) + list(review_permissions) + list(order_permissions)
    manager_group.permissions.set(all_permissions)

    print("✅ Группа 'Менеджеры' создана с правами:")
    print(f"   - Товары: добавление, изменение, удаление")
    print(f"   - Отзывы: удаление")
    print(f"   - Заказы: изменение статуса")


if __name__ == '__main__':
    import os
    import django

    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'arms_shop.settings')
    django.setup()

    setup_manager_permissions()