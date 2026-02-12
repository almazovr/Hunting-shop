from django.contrib import admin
from django.contrib.auth.models import User, Group
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import (
    Product, ProductCategory, UserProfile, Order, OrderStatus,
    OrderItem, Review, Favorite, Cart, CartItem
)


# ========== ProductCategory Admin ==========

@admin.register(ProductCategory)
class ProductCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'order', 'product_count']
    list_editable = ['order']
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ['name']

    def product_count(self, obj):
        return obj.products.count()
    product_count.short_description = 'Количество товаров'


# ========== Product Admin ==========

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'brand', 'category', 'price', 'new_price', 'is_active', 'created_at', 'reviews_count_display']
    list_filter = ['category', 'is_active', 'brand']
    search_fields = ['name', 'brand', 'category__name']
    list_editable = ['price', 'new_price', 'is_active']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = (
        ('Основная информация', {
            'fields': ('name', 'brand', 'category', 'image')
        }),
        ('Цены', {
            'fields': ('price', 'new_price')
        }),
        ('Атрибуты', {
            'fields': ('attributes',)
        }),
        ('Статус', {
            'fields': ('is_active',)
        }),
        ('Даты', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def reviews_count_display(self, obj):
        return obj.reviews_count
    reviews_count_display.short_description = 'Отзывов'

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('category')


# ========== UserProfile Inline для пользователя ==========

class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Профиль пользователя'
    fields = ['middle_name', 'gender', 'birth_date', 'phone', 'address', 'avatar']


# ========== Расширенная админка пользователя ==========

class CustomUserAdmin(BaseUserAdmin):
    inlines = [UserProfileInline]
    list_display = ['username', 'email', 'first_name', 'last_name', 'is_staff', 'is_active', 'date_joined']
    list_filter = ['is_staff', 'is_active', 'date_joined']
    search_fields = ['username', 'email', 'first_name', 'last_name']


admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)


# ========== UserProfile Admin (отдельно) ==========

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'full_name', 'phone', 'birth_date']
    search_fields = ['user__username', 'user__email', 'phone', 'middle_name']
    list_select_related = ['user']
    readonly_fields = []
    fieldsets = (
        ('Пользователь', {
            'fields': ('user',)
        }),
        ('Личная информация', {
            'fields': ('middle_name', 'gender', 'birth_date')
        }),
        ('Контакты', {
            'fields': ('phone', 'address')
        }),
        ('Аватар', {
            'fields': ('avatar',)
        }),
    )


# ========== OrderStatus Admin ==========

@admin.register(OrderStatus)
class OrderStatusAdmin(admin.ModelAdmin):
    list_display = ['name', 'description']
    search_fields = ['name']


# ========== OrderItem Inline ==========

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ['product_name', 'product_brand', 'price_at_time', 'total_price']
    fields = ['product', 'product_name', 'product_brand', 'quantity', 'price_at_time', 'total_price']


# ========== Order Admin ==========

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'status', 'total_amount', 'created_at', 'item_count']
    list_filter = ['status', 'created_at']
    search_fields = ['user__username', 'user__email']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [OrderItemInline]
    list_select_related = ['user', 'status']

    def item_count(self, obj):
        return obj.items.count()
    item_count.short_description = 'Товаров'


# ========== Review Admin ==========

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['user_name', 'product', 'rating', 'created_at', 'comment_preview']
    list_filter = ['rating', 'created_at']
    search_fields = ['user_name', 'product__name', 'comment']
    readonly_fields = ['created_at']
    list_select_related = ['product']

    def comment_preview(self, obj):
        return obj.comment[:50] + '...' if len(obj.comment) > 50 else obj.comment
    comment_preview.short_description = 'Комментарий'
    comment_preview.admin_order_field = 'comment'


# ========== Favorite Admin ==========

@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ['user', 'product', 'added_at']
    list_filter = ['added_at']
    search_fields = ['user__username', 'product__name']
    readonly_fields = ['added_at']
    list_select_related = ['user', 'product']


# ========== CartItem Inline ==========

class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0
    readonly_fields = ['added_at']
    fields = ['product', 'quantity', 'added_at']


# ========== Cart Admin ==========

@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ['user', 'total_items', 'total_price_display', 'updated_at']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [CartItemInline]
    list_select_related = ['user']

    def total_items(self, obj):
        return obj.total_items
    total_items.short_description = 'Товаров'

    def total_price_display(self, obj):
        return f"{obj.total_price} ₽"
    total_price_display.short_description = 'Сумма'


# ========== Дополнительные настройки админки ==========

admin.site.site_header = "Администрирование магазина СТАЛЬНАЯ КЛЕЩНЯ"
admin.site.site_title = "Админка СТАЛЬНАЯ КЛЕЩНЯ"
admin.site.index_title = "Управление контентом"

