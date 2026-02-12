# catalog/extra_context.py
from .models import ProductCategory

def categories_processor(request):
    """Добавляет категории в контекст всех шаблонов"""
    try:
        # Сортируем по полю order
        categories = ProductCategory.objects.all().order_by('order')
    except:
        categories = ProductCategory.objects.all().order_by('name')
    return {'categories': categories}