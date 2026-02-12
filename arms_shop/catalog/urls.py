# catalog/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views, views_api

app_name = 'catalog'

# ========== Роутер для API ==========
router = DefaultRouter()
router.register(r'categories', views_api.ProductCategoryViewSet, basename='api-categories')
router.register(r'products', views_api.ProductViewSet, basename='api-products')
router.register(r'reviews', views_api.ReviewViewSet, basename='api-reviews')
router.register(r'favorites', views_api.FavoriteViewSet, basename='api-favorites')

urlpatterns = [
    # ========== REST API  ==========
    path('api/', views_api.APIRootView.as_view(), name='api-root'),
    path('api/', include(router.urls)),
    path('api/cart/', views_api.CartViewSet.as_view({'get': 'list'}), name='api-cart-list'),
    path('api/cart/add/', views_api.CartViewSet.as_view({'post': 'add_item'}), name='api-cart-add'),
    path('api/cart/update/', views_api.CartViewSet.as_view({'put': 'update_item', 'patch': 'update_item'}),
         name='api-cart-update'),
    path('api/cart/<int:pk>/remove/', views_api.CartViewSet.as_view({'delete': 'remove_item'}), name='api-cart-remove'),
    path('api/cart/clear/', views_api.CartViewSet.as_view({'delete': 'clear'}), name='api-cart-clear'),

    # ========== Главная страница  ==========
    path('', views.index_view, name='index'),

    # ========== Остальные HTML-страницы ==========
    path('register/', views.register_ajax, name='register'),
    path('login/', views.login_ajax, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.profile_view, name='profile'),
    path('profile/orders/', views.order_history_view, name='order_history'),
    path('profile/reviews/', views.reviews_view, name='reviews'),
    path('profile/favorites/', views.favorites_view, name='favorites'),
    path('product/<int:product_id>/', views.product_detail_view, name='product_detail'),
    path('product/<int:product_id>/add-review/', views.add_review, name='add_review'),
    path('search/', views.search_view, name='search'),
    path('category/<str:slug>/', views.category_products, name='category_products'),
    path('toggle-favorite/', views.toggle_favorite, name='toggle_favorite'),
    path('cart/', views.cart_view, name='cart_view'),
    path('cart/add/<str:model_name>/<int:product_id>/', views.add_to_cart_view, name='add_to_cart'),
    path('cart/update/<int:item_id>/', views.update_cart_item, name='update_cart_item'),
    path('cart/remove/<int:item_id>/', views.remove_from_cart_view, name='remove_from_cart'),
    path('cart/clear/', views.clear_cart, name='clear_cart'),
    path('cart/checkout/', views.checkout_view, name='checkout'),
    path('order/<int:order_id>/', views.order_detail_view, name='order_detail'),

    # ========== Административные утилиты ==========
    path('admin-utils/recalculate-orders/', views.recalculate_order_totals_view, name='recalculate_orders'),
    path('admin-utils/update-order-item-names/', views.update_order_item_product_names_view, name='update_order_item_names'),
    path('admin-utils/create-missing-profiles-carts/', views.create_missing_profiles_and_carts_view, name='create_missing_profiles_carts'),
    path('admin-utils/status/', views.get_admin_utils_status_view, name='admin_utils_status'),
    path('admin-procedures/update-ratings/', views.call_update_product_ratings_proc, name='call_update_ratings_proc'),
    path('admin-procedures/remove-duplicate-favorites/', views.call_remove_duplicate_favorites_proc, name='call_remove_duplicate_favorites_proc'),
    path('admin-procedures/clean-old-cart-items/', views.call_clean_old_cart_items_proc, name='call_clean_old_cart_items_proc'),
]