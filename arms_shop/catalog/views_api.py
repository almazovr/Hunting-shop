# catalog/views_api.py
from django.conf import settings
from django.db.models import Q
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.reverse import reverse
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser
from .models import ProductCategory, Product, Review, Favorite, Cart, CartItem
from .serializers import (
    ProductCategorySerializer,
    ProductSerializer,
    ReviewSerializer,
    FavoriteSerializer,
    CartSerializer,
    CartItemSerializer
)


# ========== Корневой эндпоинт API ==========
class APIRootView(APIView):
    """
    🌐 Корневой эндпоинт API интернет-магазина

    Добро пожаловать в REST API каталога товаров!
    """
    permission_classes = [AllowAny]

    @method_decorator(cache_page(60 * 15))
    def get(self, request, format=None):
        return Response({
            'message': '🛍️ Добро пожаловать в API каталога товаров!',
            'version': 'v1.0',
            'description': 'REST API для управления товарами, категориями, отзывами, избранным и корзиной',

            'endpoints': {
                'categories': {
                    'list': reverse('api-categories-list', request=request, format=format),
                    'description': 'Список всех категорий товаров',
                    'methods': ['GET', 'POST (admin)', 'PUT/PATCH (admin)', 'DELETE (admin)'],
                    'count': ProductCategory.objects.count(),
                },
                'products': {
                    'list': reverse('api-products-list', request=request, format=format),
                    'description': 'Список всех товаров',
                    'methods': ['GET', 'POST (admin)', 'PUT/PATCH (admin)', 'DELETE (admin)'],
                    'count': Product.objects.count(),
                },
                'reviews': {
                    'list': reverse('api-reviews-list', request=request, format=format),
                    'description': 'Список всех отзывов',
                    'methods': ['GET', 'POST (auth)', 'PUT/PATCH (owner)', 'DELETE (owner/admin)'],
                    'count': Review.objects.count(),
                },
                'favorites': {
                    'list': reverse('api-favorites-list', request=request, format=format),
                    'description': 'Список избранных товаров текущего пользователя',
                    'methods': ['GET', 'POST (auth)', 'DELETE (auth)'],
                    'count': Favorite.objects.count(),
                },
                'cart': {
                    'detail': reverse('api-cart-list', request=request, format=format),
                    'description': 'Просмотр корзины текущего пользователя',
                    'methods': ['GET', 'POST (auth)', 'PUT/PATCH (auth)', 'DELETE (auth)'],
                },
            },

            'tips': [
                '💡 Добавьте ?format=json для получения чистого JSON',
                '💡 Для поиска: ?search=ноутбук',
                '💡 Для сортировки: ?ordering=-price',
                '💡 Для админских операций нужна аутентификация администратора',
            ],
        })


# ========== Кастомные права доступа ==========
class IsOwnerOrReadOnly(permissions.BasePermission):
    """
    Разрешает редактирование только владельцу объекта или админу.
    """

    def has_object_permission(self, request, view, obj):
        # Разрешаем чтение всем
        if request.method in permissions.SAFE_METHODS:
            return True

        # Разрешаем запись только владельцу или админу
        return obj.user == request.user or request.user.is_staff


class IsAdminOrReadOnly(permissions.BasePermission):
    """
    Разрешает запись только администраторам.
    """

    def has_permission(self, request, view):
        # Разрешаем чтение всем
        if request.method in permissions.SAFE_METHODS:
            return True

        # Разрешаем запись только админам
        return request.user and request.user.is_staff


# ========== ViewSet для категорий ==========
class ProductCategoryViewSet(viewsets.ModelViewSet):
    """
    API для управления категориями товаров.

    - GET: Просмотр всех категорий (доступно всем)
    - POST: Создание категории (только админ)
    - PUT/PATCH: Обновление категории (только админ)
    - DELETE: Удаление категории (только админ)
    """
    queryset = ProductCategory.objects.all()
    serializer_class = ProductCategorySerializer
    permission_classes = [IsAdminOrReadOnly]

    def get_permissions(self):
        # Для списка разрешаем всем, для остального - только админам
        if self.action == 'list' or self.action == 'retrieve':
            permission_classes = [AllowAny]
        else:
            permission_classes = [IsAdminUser]
        return [permission() for permission in permission_classes]

    def perform_create(self, serializer):
        """Создание новой категории"""
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def perform_update(self, serializer):
        """Обновление категории"""
        serializer.save()
        return Response(serializer.data)

    def perform_destroy(self, instance):
        """Удаление категории"""
        instance.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ========== ViewSet для товаров ==========
class ProductViewSet(viewsets.ModelViewSet):
    """
    API для управления товарами.

    - GET: Просмотр товаров (доступно всем)
    - POST: Создание товара (только админ)
    - PUT/PATCH: Обновление товара (только админ)
    - DELETE: Удаление товара (только админ)
    """
    serializer_class = ProductSerializer
    permission_classes = [IsAdminOrReadOnly]

    def get_queryset(self):
        queryset = Product.objects.select_related('category').prefetch_related('reviews')

        # Фильтрация по категории
        category_id = self.request.query_params.get('category_id')
        if category_id:
            queryset = queryset.filter(category_id=category_id)

        # Фильтрация по цене
        min_price = self.request.query_params.get('min_price')
        max_price = self.request.query_params.get('max_price')
        if min_price:
            queryset = queryset.filter(price__gte=min_price)
        if max_price:
            queryset = queryset.filter(price__lte=max_price)

        # Только популярные товары
        featured = self.request.query_params.get('featured')
        if featured in ['true', '1']:
            queryset = queryset.filter(featured=True)

        # Поиск по названию и описанию
        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) | Q(description__icontains=search)
            )

        # Сортировка
        ordering = self.request.query_params.get('ordering', '-created_at')
        valid_ordering = ['price', '-price', 'name', '-name', '-created_at', 'rating', '-rating']
        if ordering in valid_ordering:
            queryset = queryset.order_by(ordering)

        return queryset

    def get_permissions(self):
        if self.action == 'list' or self.action == 'retrieve':
            permission_classes = [AllowAny]
        else:
            permission_classes = [IsAdminUser]
        return [permission() for permission in permission_classes]

    def perform_create(self, serializer):
        """Создание нового товара"""
        product = serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def perform_update(self, serializer):
        """Обновление товара"""
        product = serializer.save()
        return Response(serializer.data)

    def perform_destroy(self, instance):
        """Удаление товара"""
        instance.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ========== ViewSet для отзывов ==========
class ReviewViewSet(viewsets.ModelViewSet):
    """
    API для управления отзывами.

    - GET: Просмотр отзывов (доступно всем)
    - POST: Создание отзыва (только авторизованные)
    - PUT/PATCH: Обновление своего отзыва (владелец или админ)
    - DELETE: Удаление своего отзыва (владелец или админ)
    """
    serializer_class = ReviewSerializer
    permission_classes = [IsOwnerOrReadOnly]

    def get_queryset(self):
        queryset = Review.objects.select_related('product', 'user')

        # Фильтрация по товару
        product_id = self.request.query_params.get('product_id')
        if product_id:
            queryset = queryset.filter(product_id=product_id)

        # Фильтрация по рейтингу
        rating = self.request.query_params.get('rating')
        if rating:
            queryset = queryset.filter(rating=rating)

        # Фильтрация по пользователю
        user_id = self.request.query_params.get('user_id')
        if user_id:
            queryset = queryset.filter(user_id=user_id)

        return queryset

    def perform_create(self, serializer):
        """Создание нового отзыва"""
        if not self.request.user.is_authenticated:
            return Response(
                {'error': 'Требуется аутентификация для создания отзыва'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        # Проверяем, не оставлял ли пользователь уже отзыв на этот товар
        product = serializer.validated_data['product']
        if Review.objects.filter(user=self.request.user, product=product).exists():
            return Response(
                {'error': 'Вы уже оставили отзыв на этот товар'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer.save(user=self.request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def perform_update(self, serializer):
        """Обновление отзыва"""
        serializer.save()
        return Response(serializer.data)

    def perform_destroy(self, instance):
        """Удаление отзыва"""
        instance.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ========== ViewSet для избранного ==========
class FavoriteViewSet(viewsets.ModelViewSet):
    """
    API для управления избранным.

    - GET: Просмотр своего избранного (только авторизованные)
    - POST: Добавление в избранное (только авторизованные)
    - DELETE: Удаление из избранного (только авторизованные)
    """
    serializer_class = FavoriteSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Показываем только избранное текущего пользователя"""
        return Favorite.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        """Добавление товара в избранное"""
        # Проверяем, не добавлен ли товар уже в избранное
        product = serializer.validated_data['product']
        if Favorite.objects.filter(user=self.request.user, product=product).exists():
            return Response(
                {'error': 'Этот товар уже в избранном'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer.save(user=self.request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def perform_destroy(self, instance):
        """Удаление товара из избранного"""
        # Проверяем, что пользователь удаляет свой товар
        if instance.user != self.request.user:
            return Response(
                {'error': 'Вы можете удалять только свои товары из избранного'},
                status=status.HTTP_403_FORBIDDEN
            )

        instance.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ========== ViewSet для корзины ==========
class CartViewSet(viewsets.ViewSet):
    """
    API для управления корзиной.

    - GET: Просмотр корзины (только авторизованные)
    - POST: Добавление товара в корзину (только авторизованные)
    - PUT/PATCH: Обновление количества товара (только авторизованные)
    - DELETE: Удаление товара из корзины (только авторизованные)
    """
    permission_classes = [IsAuthenticated]

    def list(self, request):
        """Просмотр корзины текущего пользователя"""
        cart, created = Cart.objects.get_or_create(user=request.user)
        serializer = CartSerializer(cart, context={'request': request})
        return Response(serializer.data)

    @action(detail=False, methods=['post'])
    def add_item(self, request):
        """Добавление товара в корзину"""
        cart, created = Cart.objects.get_or_create(user=request.user)

        product_id = request.data.get('product_id')
        quantity = request.data.get('quantity', 1)

        if not product_id:
            return Response(
                {'error': 'product_id обязателен'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            return Response(
                {'error': 'Товар не найден'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Проверяем, есть ли уже такой товар в корзине
        cart_item, created = CartItem.objects.get_or_create(
            cart=cart,
            product=product,
            defaults={'quantity': quantity}
        )

        if not created:
            # Если товар уже есть, увеличиваем количество
            cart_item.quantity += int(quantity)
            cart_item.save()

        serializer = CartSerializer(cart, context={'request': request})
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['put', 'patch'])
    def update_item(self, request):
        """Обновление количества товара в корзине"""
        item_id = request.data.get('item_id')
        quantity = request.data.get('quantity')

        if not item_id or not quantity:
            return Response(
                {'error': 'item_id и quantity обязательны'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            cart_item = CartItem.objects.get(id=item_id, cart__user=request.user)
        except CartItem.DoesNotExist:
            return Response(
                {'error': 'Товар не найден в корзине'},
                status=status.HTTP_404_NOT_FOUND
            )

        cart_item.quantity = int(quantity)
        if cart_item.quantity <= 0:
            cart_item.delete()
            message = 'Товар удалён из корзины'
        else:
            cart_item.save()
            message = 'Количество товара обновлено'

        cart = Cart.objects.get(user=request.user)
        serializer = CartSerializer(cart, context={'request': request})
        return Response({
            'message': message,
            'cart': serializer.data
        })

    @action(detail=True, methods=['delete'])
    def remove_item(self, request, pk=None):
        """Удаление товара из корзины"""
        try:
            cart_item = CartItem.objects.get(id=pk, cart__user=request.user)
            cart_item.delete()
            return Response({
                'message': 'Товар удалён из корзины',
                'success': True
            }, status=status.HTTP_200_OK)
        except CartItem.DoesNotExist:
            return Response(
                {'error': 'Товар не найден в корзине'},
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=False, methods=['delete'])
    def clear(self, request):
        """Очистка всей корзины"""
        cart, created = Cart.objects.get_or_create(user=request.user)
        cart.cartitem_set.all().delete()

        return Response({
            'message': 'Корзина очищена',
            'success': True
        }, status=status.HTTP_200_OK)