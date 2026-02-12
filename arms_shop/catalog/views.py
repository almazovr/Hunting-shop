import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.db.models import Avg, Count, Sum, Q
from django.contrib.auth.models import User
from django.db import transaction
from decimal import Decimal

from .models import (
    Product, ProductCategory, Review, UserProfile, Order, OrderStatus,
    Favorite, Cart, CartItem, OrderItem
)


# ========== Административные утилиты ==========

def is_staff_or_superuser(user):
    """Проверка прав доступа для административных функций"""
    return user.is_staff or user.is_superuser


@user_passes_test(is_staff_or_superuser)
@require_http_methods(["POST"])
@transaction.atomic
def recalculate_order_totals_view(request):
    """
    Пересчитывает общую сумму всех заказов на основе элементов заказа.
    """
    updated_count = 0
    errors = []

    try:
        orders = Order.objects.prefetch_related('items').all()

        for order in orders:
            total = Decimal('0.00')
            for item in order.items.all():
                item_price = item.price_at_time if item.price_at_time is not None else Decimal('0.00')
                total += item_price * item.quantity

            if order.total_amount != total:
                order.total_amount = total
                order.save(update_fields=['total_amount'])
                updated_count += 1

        return JsonResponse({
            'status': 'success',
            'message': f'Успешно обновлено {updated_count} заказов из {orders.count()}',
            'updated_orders_count': updated_count,
            'total_orders': orders.count()
        })

    except Exception as e:
        errors.append(str(e))
        return JsonResponse({
            'status': 'error',
            'message': 'Ошибка при пересчёте заказов',
            'errors': errors
        }, status=500)


@user_passes_test(is_staff_or_superuser)
@require_http_methods(["POST"])
@transaction.atomic
def update_order_item_product_names_view(request):
    """
    Обновляет названия и бренды товаров в элементах заказа из актуальных данных товаров.
    """
    updated_count = 0
    errors = []

    try:
        order_items = OrderItem.objects.select_related('product').filter(product__isnull=False)

        for item in order_items:
            try:
                item.product_name = item.product.name
                item.product_brand = item.product.brand
                item.save(update_fields=['product_name', 'product_brand'])
                updated_count += 1
            except Exception as item_error:
                errors.append(f'Ошибка обновления элемента {item.id}: {str(item_error)}')
                continue

        return JsonResponse({
            'status': 'success',
            'message': f'Успешно обновлено {updated_count} элементов заказа из {order_items.count()}',
            'updated_items_count': updated_count,
            'total_items': order_items.count(),
            'errors_count': len(errors)
        })

    except Exception as e:
        errors.append(str(e))
        return JsonResponse({
            'status': 'error',
            'message': 'Ошибка при обновлении элементов заказа',
            'errors': errors
        }, status=500)


@user_passes_test(is_staff_or_superuser)
@require_http_methods(["POST"])
@transaction.atomic
def create_missing_profiles_and_carts_view(request):
    """
    Создаёт профили пользователей и корзины для всех пользователей, у которых их нет.
    """
    profiles_created = 0
    carts_created = 0
    errors = []

    try:
        for user in User.objects.all():
            try:
                profile, profile_created = UserProfile.objects.get_or_create(
                    user=user,
                    defaults={'middle_name': '', 'gender': '', 'phone': ''}
                )
                if profile_created:
                    profiles_created += 1

                cart, cart_created = Cart.objects.get_or_create(user=user)
                if cart_created:
                    carts_created += 1

            except Exception as user_error:
                errors.append(f'Ошибка для пользователя {user.username}: {str(user_error)}')
                continue

        return JsonResponse({
            'status': 'success',
            'message': 'Профили и корзины успешно созданы',
            'profiles_created': profiles_created,
            'carts_created': carts_created,
            'total_users': User.objects.count(),
            'errors_count': len(errors)
        })

    except Exception as e:
        errors.append(str(e))
        return JsonResponse({
            'status': 'error',
            'message': 'Ошибка при создании профилей и корзин',
            'errors': errors
        }, status=500)


@user_passes_test(is_staff_or_superuser)
@require_http_methods(["GET"])
def get_admin_utils_status_view(request):
    """
    Возвращает статистику для админских утилит.
    """
    try:
        # Статистика заказов
        total_orders = Order.objects.count()
        orders_with_items = Order.objects.filter(items__isnull=False).distinct().count()

        # Статистика элементов заказа
        total_order_items = OrderItem.objects.count()
        order_items_with_product = OrderItem.objects.filter(product__isnull=False).count()

        # Статистика пользователей
        total_users = User.objects.count()
        users_with_profile = UserProfile.objects.count()
        users_with_cart = Cart.objects.count()

        # Статистика товаров
        total_products = Product.objects.count()
        active_products = Product.objects.filter(is_active=True).count()

        # Статистика отзывов
        total_reviews = Review.objects.count()

        # Статистика избранного
        total_favorites = Favorite.objects.count()

        return JsonResponse({
            'status': 'success',
            'data': {
                'orders': {
                    'total': total_orders,
                    'with_items': orders_with_items,
                    'without_items': total_orders - orders_with_items
                },
                'order_items': {
                    'total': total_order_items,
                    'with_product': order_items_with_product,
                    'without_product': total_order_items - order_items_with_product
                },
                'users': {
                    'total': total_users,
                    'with_profile': users_with_profile,
                    'without_profile': total_users - users_with_profile,
                    'with_cart': users_with_cart,
                    'without_cart': total_users - users_with_cart
                },
                'products': {
                    'total': total_products,
                    'active': active_products,
                    'inactive': total_products - active_products
                },
                'reviews': {
                    'total': total_reviews
                },
                'favorites': {
                    'total': total_favorites
                }
            }
        })

    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=500)


# ========== Основные представления ==========

def index_view(request):
    products = Product.objects.filter(is_active=True).select_related(
        'category'
    ).prefetch_related('reviews')[:12]

    product_data = []
    for product in products:
        avg_rating = product.average_rating
        reviews_count = product.reviews_count

        is_favorite = False
        if request.user.is_authenticated:
            is_favorite = Favorite.objects.filter(
                user=request.user,
                product=product
            ).exists()

        product_data.append({
            'id': product.id,
            'name': product.name,
            'brand': product.brand,
            'price': float(product.price),
            'new_price': float(product.new_price) if product.new_price else None,
            'image': product.image.url if product.image else None,
            'type': product.category.name,
            'model_name': product.category.slug,
            'extra_info': product.get_extra_info(),
            'rating': avg_rating,
            'reviews_count': reviews_count,
            'is_favorite': is_favorite,
        })

    context = {'products': product_data}
    return render(request, 'index.html', context)


@login_required
def profile_view(request):
    profile, created = UserProfile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        user = request.user
        user.first_name = request.POST.get('first_name', user.first_name)
        user.last_name = request.POST.get('last_name', user.last_name)
        user.email = request.POST.get('email', user.email)
        user.save()

        profile.middle_name = request.POST.get('middle_name', '')
        profile.phone = request.POST.get('phone', '')
        profile.address = request.POST.get('address', '')
        profile.gender = request.POST.get('gender', '')

        birth_date = request.POST.get('birth_date')
        if birth_date:
            profile.birth_date = birth_date
        else:
            profile.birth_date = None

        if 'avatar' in request.FILES:
            profile.avatar = request.FILES['avatar']

        profile.save()
        messages.success(request, 'Профиль успешно обновлен!')
        return redirect('catalog:profile')

    cart_status = OrderStatus.objects.filter(name="В корзине").first()
    current_orders = Order.objects.filter(
        user=request.user
    ).exclude(
        status=cart_status
    ).exclude(
        status__name__in=["Доставлен", "Отменён"]
    ).order_by('-created_at')

    order_history = Order.objects.filter(
        user=request.user,
        status__name__in=["Доставлен", "Отменён"]
    ).order_by('-created_at')

    # ИСПРАВЛЕНО: используем user_name вместо user
    user_reviews = Review.objects.filter(
        user_name=request.user.username
    ).order_by('-created_at')

    favorites = Favorite.objects.filter(user=request.user).select_related('product')

    all_orders = Order.objects.filter(user=request.user)
    total_orders = all_orders.count()
    active_orders = current_orders.count()
    total_spent = all_orders.aggregate(Sum('total_amount'))['total_amount__sum'] or 0
    last_order = all_orders.order_by('-created_at').first()

    context = {
        'profile': profile,
        'current_orders': current_orders,
        'order_history': order_history,
        'user_reviews': user_reviews,
        'favorites': favorites,
        'active_tab': 'profile',
        'stats': {
            'active_orders': active_orders,
            'total_orders': total_orders,
            'total_spent': total_spent,
            'last_order': last_order.created_at if last_order else None,
        }
    }

    return render(request, 'catalog/profile.html', context)


@require_http_methods(["POST"])
def register_ajax(request):
    username = request.POST.get('username')
    email = request.POST.get('email')
    password = request.POST.get('password')
    phone = request.POST.get('phone', '')

    errors = {}
    if not username or len(username) < 3:
        errors['username'] = 'Имя пользователя должно содержать не менее 3 символов'
    if not email:
        errors['email'] = 'Email обязателен'
    else:
        try:
            validate_email(email)
        except ValidationError:
            errors['email'] = 'Неверный формат email'
    if not password or len(password) < 6:
        errors['password'] = 'Пароль должен содержать не менее 6 символов'
    if User.objects.filter(username=username).exists():
        errors['username'] = 'Пользователь с таким именем уже существует'
    if User.objects.filter(email=email).exists():
        errors['email'] = 'Пользователь с таким email уже существует'

    if errors:
        return JsonResponse({'success': False, 'errors': errors}, status=400)

    try:
        user = User.objects.create_user(username=username, email=email, password=password)
        user.profile.phone = phone
        user.profile.save()
        user = authenticate(username=username, password=password)
        if user is not None:
            login(request, user)
        return JsonResponse({
            'success': True,
            'message': 'Регистрация успешна!',
            'user': {'id': user.id, 'username': user.username, 'email': user.email}
        })
    except Exception as e:
        return JsonResponse({'success': False, 'errors': {'general': str(e)}}, status=500)

    return JsonResponse({'success': False}, status=400)


@require_http_methods(["POST"])
def login_ajax(request):
    identifier = request.POST.get('identifier')
    password = request.POST.get('password')

    if not identifier or not password:
        return JsonResponse({'success': False, 'errors': {'general': 'Пожалуйста, заполните все поля'}}, status=400)

    user = None
    try:
        try:
            user_obj = User.objects.get(email=identifier)
            user = authenticate(username=user_obj.username, password=password)
        except User.DoesNotExist:
            user = authenticate(username=identifier, password=password)
    except Exception:
        return JsonResponse({'success': False, 'errors': {'general': 'Ошибка при входе'}}, status=500)

    if user is not None:
        login(request, user)
        return JsonResponse({
            'success': True,
            'message': 'Вход выполнен успешно!',
            'user': {'id': user.id, 'username': user.username, 'email': user.email}
        })
    else:
        return JsonResponse({'success': False, 'errors': {'general': 'Неверные учетные данные'}}, status=401)

    return JsonResponse({'success': False}, status=400)


@login_required
def logout_view(request):
    logout(request)
    return redirect('catalog:index')


@login_required
def order_history_view(request):
    """История заказов """
    orders = Order.objects.filter(
        user=request.user
    ).select_related('status').prefetch_related(
        'items__product'
    ).order_by('-created_at')

    print(f"Найдено заказов: {orders.count()}")
    for order in orders:
        print(f"Заказ #{order.id}: статус={order.status.name}, сумма={order.total_amount}")

    context = {
        'orders': orders,
        'active_tab': 'orders'
    }
    return render(request, 'catalog/order_history.html', context)


@login_required
def reviews_view(request):
    reviews = Review.objects.filter(
        user_name=request.user.username
    ).order_by('-created_at')

    context = {'reviews': reviews, 'active_tab': 'reviews'}
    return render(request, 'catalog/reviews.html', context)


def product_detail_view(request, product_id):
    """Детальная страница товара БЕЗ обработки формы отзыва (только GET)"""
    product = get_object_or_404(Product, id=product_id, is_active=True)

    reviews = product.reviews.all().order_by('-created_at')
    avg_rating = product.average_rating
    reviews_count = product.reviews_count

    # Характеристики из JSON
    characteristics = []
    if product.attributes:
        for key, value in product.attributes.items():
            label = product._get_attribute_label(key)
            characteristics.append((label, str(value)))

    is_favorite = False
    if request.user.is_authenticated:
        is_favorite = Favorite.objects.filter(
            user=request.user,
            product=product
        ).exists()

    user_has_review = False
    if request.user.is_authenticated:
        user_has_review = Review.objects.filter(
            user_name=request.user.username,
            product=product
        ).exists()

    context = {
        'product': product,
        'reviews': reviews,
        'rating': avg_rating,
        'reviews_count': reviews_count,
        'extra_info': product.get_extra_info(),
        'characteristics': characteristics,
        'is_favorite': is_favorite,
        'model_name': product.category.slug,
        'product_type': product.category.name,
        'user_has_review': user_has_review,  # Передаем флаг в шаблон
    }

    return render(request, 'catalog/product_detail.html', context)


@csrf_exempt
@require_http_methods(["POST"])
@login_required
def toggle_favorite(request):
    """Добавить/удалить товар из избранного"""
    try:
        data = json.loads(request.body)
        product_id = data.get('product_id')

        if not product_id:
            return JsonResponse({'success': False, 'error': 'Не указан товар'})

        product = get_object_or_404(Product, id=product_id)

        favorite_exists = Favorite.objects.filter(
            user=request.user,
            product=product
        ).exists()

        if favorite_exists:
            Favorite.objects.filter(user=request.user, product=product).delete()
            return JsonResponse({
                'success': True,
                'action': 'removed',
                'message': 'Товар удалён из избранного'
            })
        else:
            Favorite.objects.create(user=request.user, product=product)
            return JsonResponse({
                'success': True,
                'action': 'added',
                'message': 'Товар добавлен в избранное'
            })

    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Неверный формат данных'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_http_methods(["POST"])
def add_review(request, product_id):
    try:
        product = get_object_or_404(Product, id=product_id, is_active=True)
        rating = int(request.POST.get('rating', 0))
        comment = request.POST.get('comment', '').strip()

        # Валидация
        if rating < 1 or rating > 5:
            return JsonResponse({'success': False, 'error': 'Оценка должна быть от 1 до 5'})
        if len(comment) < 10:
            return JsonResponse({'success': False, 'error': 'Комментарий должен содержать не менее 10 символов'})

        # Проверяем, не оставлял ли пользователь уже отзыв
        if Review.objects.filter(user_name=request.user.username, product=product).exists():
            return JsonResponse({'success': False, 'error': 'Вы уже оставляли отзыв на этот товар'})

        # Создаем отзыв
        review = Review.objects.create(
            user_name=request.user.username,  # ИСПРАВЛЕНО: используем username
            product=product,
            rating=rating,
            comment=comment
        )

        return JsonResponse({
            'success': True,
            'message': 'Отзыв успешно добавлен!',
            'review': {
                'user_name': review.user_name,
                'rating': review.rating,
                'comment': review.comment,
                'created_at': review.created_at.strftime('%d.%m.%Y %H:%M')
            }
        })

    except Exception as e:
        return JsonResponse({'success': False, 'error': 'Произошла ошибка при добавлении отзыва'}, status=400)

@login_required
def favorites_view(request):
    favorites = Favorite.objects.filter(user=request.user).select_related('product')
    favorite_items = []
    for favorite in favorites:
        product = favorite.product
        item_data = {
            'id': product.id,
            'name': product.name,
            'price': float(product.price),
            'added_at': favorite.added_at,
            'category': product.category.name,
            'image': product.image.url if product.image else None,
            'new_price': float(product.new_price) if product.new_price else None,
            'reviews_count': product.reviews_count,
            'rating': product.average_rating,
            'extra_info': product.get_extra_info(),
        }
        favorite_items.append(item_data)

    context = {'favorites': favorite_items, 'active_tab': 'favorites'}
    return render(request, 'catalog/favorites.html', context)


@login_required
def cart_view(request):
    try:
        cart = Cart.objects.get(user=request.user)
        cart_items = cart.items.all().select_related('product')
        for item in cart_items:
            current_price = item.product.get_final_price()
            if item.product_price != current_price:
                item.save()
        context = {
            'cart': cart,
            'cart_items': cart_items,
            'total_price': cart.total_price,
            'total_items': cart.total_items,
            'active_tab': 'cart'
        }
    except Cart.DoesNotExist:
        context = {
            'cart': None,
            'cart_items': [],
            'total_price': 0,
            'total_items': 0,
            'active_tab': 'cart'
        }
    return render(request, 'catalog/cart.html', context)


@login_required
def add_to_cart_view(request, model_name, product_id):
    if request.method == 'POST':
        quantity = int(request.POST.get('quantity', 1))
        try:
            product = get_object_or_404(Product, id=product_id)
            cart, created = Cart.objects.get_or_create(user=request.user)

            if quantity > 10:
                error_msg = 'Максимальное количество одного товара — 10 шт.'
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({'success': False, 'message': error_msg}, status=400)
                messages.error(request, error_msg)
                return redirect(request.META.get('HTTP_REFERER', 'catalog:index'))

            cart_item, created = CartItem.objects.get_or_create(
                cart=cart,
                product=product,
                defaults={'quantity': quantity}
            )
            if not created:
                new_quantity = cart_item.quantity + quantity
                if new_quantity > 10:
                    error_msg = f'Нельзя добавить больше 10 шт. товара "{product.name}"'
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({'success': False, 'message': error_msg}, status=400)
                    messages.error(request, error_msg)
                    return redirect(request.META.get('HTTP_REFERER', 'catalog:index'))
                cart_item.quantity = new_quantity
                cart_item.save()

            cart.refresh_from_db()
            response_data = {
                'success': True,
                'message': f'Товар "{product.name}" добавлен в корзину',
                'cart_count': cart.total_items,
                'cart_total': float(cart.total_price)
            }
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse(response_data)
            messages.success(request, response_data['message'])

        except Exception as e:
            error_msg = f'Ошибка при добавлении товара: {str(e)}'
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'message': error_msg}, status=500)
            messages.error(request, error_msg)

        return redirect(request.META.get('HTTP_REFERER', 'catalog:index'))
    return redirect('catalog:index')


@login_required
def update_cart_item(request, item_id):
    if request.method == 'POST':
        try:
            cart_item = CartItem.objects.get(id=item_id, cart__user=request.user)
            quantity = int(request.POST.get('quantity', cart_item.quantity))

            if quantity > 10:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Максимальное количество одного товара — 10 шт.'
                    }, status=400)
                messages.error(request, 'Максимальное количество одного товара — 10 шт.')
                return redirect('catalog:cart_view')

            if quantity <= 0:
                product_name = cart_item.product.name
                cart_item.delete()
                message = f'Товар "{product_name}" удален из корзины'
            else:
                cart_item.quantity = quantity
                cart_item.save()
                message = 'Количество обновлено'

            cart = Cart.objects.get(user=request.user)
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': message,
                    'item_total': float(cart_item.total_price) if quantity > 0 else 0,
                    'cart_total': float(cart.total_price),
                    'cart_count': cart.total_items
                })
            messages.success(request, message)
        except CartItem.DoesNotExist:
            messages.error(request, 'Товар не найден в корзине')
    return redirect('catalog:cart_view')


@login_required
def remove_from_cart_view(request, item_id):
    if request.method == 'POST':
        try:
            cart_item = CartItem.objects.get(id=item_id, cart__user=request.user)
            product_name = cart_item.product.name
            cart_item.delete()
            messages.success(request, f'Товар "{product_name}" удален из корзины')
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                cart = Cart.objects.get(user=request.user)
                return JsonResponse({
                    'success': True,
                    'message': 'Товар удален из корзины',
                    'cart_total': float(cart.total_price),
                    'cart_count': cart.total_items
                })
        except CartItem.DoesNotExist:
            messages.error(request, 'Товар не найден в корзине')
    return redirect('catalog:cart_view')


@login_required
@require_http_methods(["POST"])
def clear_cart(request):
    try:
        cart = Cart.objects.get(user=request.user)
        cart.clear()

        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': 'Корзина очищена',
                'cart_count': 0,
                'cart_total': 0
            })
        else:
            messages.success(request, 'Корзина очищена')
            return redirect('catalog:cart_view')

    except Cart.DoesNotExist:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': False,
                'message': 'Корзина не найдена'
            }, status=404)
        else:
            messages.error(request, 'Корзина не найдена')
            return redirect('catalog:cart_view')


@login_required
def checkout_view(request):
    """Оформление заказа"""
    try:
        cart = Cart.objects.get(user=request.user)

        if cart.total_items == 0:
            messages.warning(request, 'Ваша корзина пуста')
            return redirect('catalog:cart_view')

        status, created = OrderStatus.objects.get_or_create(
            name='Ожидание',
            defaults={'description': 'Заказ ожидает обработки'}
        )

        order = Order.objects.create(
            user=request.user,
            status=status,
            total_amount=cart.total_price
        )

        for cart_item in cart.items.all():
            OrderItem.objects.create(
                order=order,
                product=cart_item.product,
                product_name=cart_item.product.name,
                product_brand=cart_item.product.brand,
                quantity=cart_item.quantity,
                price_at_time=cart_item.product_price
            )

        cart.clear()

        messages.success(request, f'Заказ #{order.id} успешно оформлен!')
        return redirect('catalog:order_detail', order_id=order.id)

    except Cart.DoesNotExist:
        messages.error(request, 'Корзина не найдена')
        return redirect('catalog:cart_view')


@login_required
def order_detail_view(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    order_items = order.items.all().select_related('product')
    context = {'order': order, 'order_items': order_items}
    return render(request, 'catalog/order_detail.html', context)


def search_view(request):
    """Поиск товаров с фильтрацией по атрибутам"""
    query = request.GET.get('q', '').strip()
    products = Product.objects.none()
    all_search_results = Product.objects.none()

    filter_options = {}
    active_filters = {}

    if query:
        all_search_results = Product.objects.filter(
            is_active=True
        ).filter(
            Q(name__icontains=query) |
            Q(brand__icontains=query) |
            Q(description__icontains=query) |
            Q(attributes__icontains=query)
        )

        products = all_search_results



        categories_in_results = all_search_results.values_list('category', flat=True).distinct()

        all_products_in_categories = Product.objects.filter(
            category__in=categories_in_results,
            is_active=True
        )

        all_attributes = {}
        for product in all_products_in_categories:
            if product.attributes:
                for key, value in product.attributes.items():
                    if key not in all_attributes:
                        all_attributes[key] = set()
                    if value:  # Игнорируем пустые значения
                        all_attributes[key].add(str(value))

        for key, values in all_attributes.items():
            filter_options[key] = sorted(list(values))

        if request.GET:
            for attr_key in all_attributes.keys():
                param_name = f'attr_{attr_key}'
                attr_value = request.GET.get(param_name)
                if attr_value:
                    products = products.filter(
                        attributes__has_key=attr_key,
                        attributes__contains={attr_key: attr_value}
                    )
                    active_filters[attr_key] = attr_value

            min_price = request.GET.get('min_price')
            max_price = request.GET.get('max_price')

            price_q = Q()
            if min_price:
                try:
                    min_price = float(min_price)
                    price_q &= (Q(new_price__gte=min_price) | (Q(new_price__isnull=True) & Q(price__gte=min_price)))
                except ValueError:
                    pass

            if max_price:
                try:
                    max_price = float(max_price)
                    price_q &= (Q(new_price__lte=max_price) | (Q(new_price__isnull=True) & Q(price__lte=max_price)))
                except ValueError:
                    pass

            if price_q:
                products = products.filter(price_q)

            on_sale = request.GET.get('on_sale')
            if on_sale == 'true':
                products = products.exclude(new_price__isnull=True)

    product_data = []
    for product in products.select_related('category').prefetch_related('reviews'):
        avg_rating = product.average_rating
        reviews_count = product.reviews_count

        is_favorite = False
        if request.user.is_authenticated:
            is_favorite = Favorite.objects.filter(
                user=request.user,
                product=product
            ).exists()

        product_data.append({
            'id': product.id,
            'name': product.name,
            'brand': product.brand,
            'price': float(product.price),
            'new_price': float(product.new_price) if product.new_price else None,
            'image': product.image.url if product.image else None,
            'type': product.category.name,
            'model_name': product.category.slug,
            'extra_info': product.get_extra_info(),
            'rating': avg_rating,
            'reviews_count': reviews_count,
            'is_favorite': is_favorite,
            'attributes': product.attributes or {},  # Добавляем атрибуты для карточки товара
        })

    context = {
        'products': product_data,
        'query': query,
        'total_results': len(product_data),
        'filter_options': filter_options,
        'active_filters': active_filters,
        'min_price_filter': request.GET.get('min_price', ''),
        'max_price_filter': request.GET.get('max_price', ''),
        'on_sale_filter': request.GET.get('on_sale', ''),
    }
    return render(request, 'catalog/search_results.html', context)


def category_products(request, slug):
    """Страница товаров по категории с фильтрацией"""
    category = get_object_or_404(ProductCategory, slug=slug)

    # Получаем все товары категории
    products = Product.objects.filter(
        category=category,
        is_active=True
    ).select_related('category').prefetch_related('reviews')

    all_attributes = {}
    for product in products:
        if product.attributes:
            for key, value in product.attributes.items():
                if key not in all_attributes:
                    all_attributes[key] = set()
                if value:
                    all_attributes[key].add(str(value))

    filter_options = {}
    for key, values in all_attributes.items():
        filter_options[key] = sorted(list(values))

    # Применяем фильтрацию
    filtered_products = products
    active_filters = {}

    if request.GET:
        # Фильтрация по атрибутам
        for attr_key in all_attributes.keys():
            attr_value = request.GET.get(f'attr_{attr_key}')
            if attr_value:
                filtered_products = filtered_products.filter(
                    attributes__has_key=attr_key,
                    attributes__contains={attr_key: attr_value}
                )
                active_filters[attr_key] = attr_value

        # Фильтрация по цене
        min_price = request.GET.get('min_price')
        max_price = request.GET.get('max_price')
        if min_price:
            filtered_products = filtered_products.filter(price__gte=min_price)
        if max_price:
            filtered_products = filtered_products.filter(price__lte=max_price)

        # Фильтрация по наличию скидки
        on_sale = request.GET.get('on_sale')
        if on_sale == 'true':
            filtered_products = filtered_products.exclude(new_price__isnull=True)

    product_data = []
    for product in filtered_products:
        avg_rating = product.average_rating
        reviews_count = product.reviews_count

        is_favorite = False
        if request.user.is_authenticated:
            is_favorite = Favorite.objects.filter(
                user=request.user,
                product=product
            ).exists()

        product_data.append({
            'id': product.id,
            'name': product.name,
            'brand': product.brand,
            'price': float(product.price),
            'new_price': float(product.new_price) if product.new_price else None,
            'image': product.image.url if product.image else None,
            'type': product.category.name,
            'model_name': product.category.slug,
            'extra_info': product.get_extra_info(),
            'rating': avg_rating,
            'reviews_count': reviews_count,
            'is_favorite': is_favorite,
            'attributes': product.attributes or {},
        })

    context = {
        'category': category,
        'products': product_data,
        'filter_options': filter_options,
        'active_filters': active_filters,
        'min_price_filter': request.GET.get('min_price', ''),
        'max_price_filter': request.GET.get('max_price', ''),
        'on_sale_filter': request.GET.get('on_sale', ''),
    }
    return render(request, 'catalog/category_products.html', context)


# ========== Новые административные процедуры ==========

@user_passes_test(is_staff_or_superuser)
@require_http_methods(["POST"])
@transaction.atomic
def call_update_product_ratings_proc(request):

    try:
        from django.db import connection

        products_with_reviews = Product.objects.filter(
            reviews__isnull=False
        ).distinct().count()

        with connection.cursor() as cursor:
            cursor.execute("CALL update_product_ratings_proc()")

        return JsonResponse({
            'status': 'success',
            'message': f'Рейтинги обновлены для {products_with_reviews} товаров',
            'products_updated': products_with_reviews
        })

    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': 'Ошибка при обновлении рейтингов',
            'error': str(e)
        }, status=500)


@user_passes_test(is_staff_or_superuser)
@require_http_methods(["POST"])
@transaction.atomic
def call_remove_duplicate_favorites_proc(request):

    try:
        from django.db import connection

        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT COUNT(*) FROM catalog_favorite f1
                WHERE EXISTS (
                    SELECT 1 FROM catalog_favorite f2
                    WHERE f2.user_id = f1.user_id
                      AND f2.product_id = f1.product_id
                      AND f2.added_at > f1.added_at
                )
            """)
            duplicates_before = cursor.fetchone()[0]

        with connection.cursor() as cursor:
            cursor.execute("CALL remove_duplicate_favorites_proc()")

        return JsonResponse({
            'status': 'success',
            'message': f'Удалено {duplicates_before} дубликатов из избранного',
            'duplicates_removed': duplicates_before
        })

    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': 'Ошибка при удалении дубликатов',
            'error': str(e)
        }, status=500)


@user_passes_test(is_staff_or_superuser)
@require_http_methods(["POST"])
@transaction.atomic
def call_clean_old_cart_items_proc(request):

    try:
        from django.db import connection

        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT COUNT(*) FROM catalog_cartitem
                WHERE added_at < NOW() - INTERVAL '10 days'
            """)
            old_items_before = cursor.fetchone()[0]

        with connection.cursor() as cursor:
            cursor.execute("CALL clean_old_cart_items_proc()")

        return JsonResponse({
            'status': 'success',
            'message': f'Удалено {old_items_before} старых товаров из корзин',
            'items_removed': old_items_before,
            'days_threshold': 10
        })

    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': 'Ошибка при очистке старых товаров',
            'error': str(e)
        }, status=500)