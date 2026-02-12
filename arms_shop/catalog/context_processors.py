# catalog/context_processors.py
from .models import Favorite


def cart_context(request):
    context = {}

    # Количество избранных товаров
    if request.user.is_authenticated:
        context['favorites_count'] = Favorite.objects.filter(user=request.user).count()
    else:
        context['favorites_count'] = 0

    context['cart_count'] = 0  #
    context['cart_total'] = 0

    return context