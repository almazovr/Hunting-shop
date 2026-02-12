from django.core.exceptions import ValidationError
from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from decimal import Decimal
import os


def upload_to(instance, filename):
    """Функция для определения пути загрузки изображений"""
    model_name = instance.__class__.__name__.lower()
    return os.path.join('catalog', model_name, filename)


# ========== Модель категории товара ==========

class ProductCategory(models.Model):
    """Категории товаров"""
    name = models.CharField(max_length=100, unique=True, verbose_name='Название категории')
    slug = models.SlugField(max_length=100, unique=True, verbose_name='URL-имя')
    description = models.TextField(blank=True, verbose_name='Описание')
    order = models.IntegerField(default=0, verbose_name='Порядок сортировки')

    class Meta:
        verbose_name = 'Категория товара'
        verbose_name_plural = 'Категории товаров'
        ordering = ['order', 'name']

    def __str__(self):
        return self.name


# ========== Единая модель товара ==========

class Product(models.Model):
    """Единая модель для всех товаров"""

    # Основные поля
    name = models.CharField(max_length=255, verbose_name='Название')
    brand = models.CharField(max_length=100, verbose_name='Бренд')
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Старая цена')
    new_price = models.DecimalField(
        max_digits=10, decimal_places=2,
        null=True, blank=True,
        verbose_name='Новая цена'
    )
    image = models.ImageField(
        upload_to='products/',
        null=True, blank=True,
        verbose_name='Изображение'
    )

    # Категория товара
    category = models.ForeignKey(
        ProductCategory,
        on_delete=models.PROTECT,
        related_name='products',
        verbose_name='Категория'
    )

    # Специфичные атрибуты (хранятся в JSON)
    attributes = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Атрибуты товара'
    )

    # Мета-информация
    is_active = models.BooleanField(default=True, verbose_name='Активен')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')

    class Meta:
        verbose_name = 'Товар'
        verbose_name_plural = 'Товары'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['category', '-created_at']),
            models.Index(fields=['brand']),
        ]

    def __str__(self):
        return f"{self.brand} {self.name}"

    def get_discount(self):
        """Рассчитывает скидку в процентах"""
        if self.new_price and self.price > self.new_price:
            return ((self.price - self.new_price) / self.price) * 100
        return None

    def get_final_price(self):
        """Возвращает текущую цену (новую если есть, иначе старую)"""
        return self.new_price if self.new_price else self.price

    def get_model_name(self):
        """Для совместимости с существующим кодом"""
        return self.category.slug

    def get_extra_info(self):
        """Возвращает строку с основными характеристиками для отображения"""
        info_parts = []

        # Общие поля
        if self.brand:
            info_parts.append(f"Бренд: {self.brand}")

        # Специфичные атрибуты из JSON
        if self.attributes:
            priority_attrs = ['caliber', 'type', 'subtype', 'country', 'steel_grade', 'muzzle_energy_joules']
            for attr in priority_attrs:
                if attr in self.attributes:
                    label = self._get_attribute_label(attr)
                    value = self.attributes[attr]
                    if value:
                        info_parts.append(f"{label}: {value}")

        return ', '.join(info_parts[:3])

    def _get_attribute_label(self, attr_name):
        """Возвращает человекочитаемое название атрибута"""
        labels = {
            'caliber': 'Калибр',
            'barrel_length': 'Длина ствола',
            'type': 'Тип',
            'subtype': 'Подтип',
            'country': 'Страна',
            'country_of_origin': 'Страна происхождения',
            'steel_grade': 'Марка стали',
            'muzzle_energy_joules': 'Энергия',
        }
        return labels.get(attr_name, attr_name.capitalize())

    @property
    def reviews_count(self):
        """Количество отзывов"""
        return self.reviews.count()

    @property
    def average_rating(self):
        """Средний рейтинг"""
        from django.db.models import Avg
        avg = self.reviews.aggregate(Avg('rating'))['rating__avg']
        return round(avg) if avg else 0

    def clean(self):
        if self.new_price and self.new_price >= self.price:
            self.new_price = None

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)


# ========== Модель профиля пользователя ==========

class UserProfile(models.Model):
    GENDER_CHOICES = [
        ('male', 'Мужской'),
        ('female', 'Женский'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    middle_name = models.CharField(max_length=100, blank=True, verbose_name='Отчество')
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, blank=True, verbose_name='Пол')
    birth_date = models.DateField(null=True, blank=True, verbose_name='Дата рождения')
    phone = models.CharField(max_length=20, blank=True, verbose_name='Телефон')
    address = models.TextField(blank=True, verbose_name='Адрес')
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True, verbose_name='Аватар')

    class Meta:
        verbose_name = 'Профиль пользователя'
        verbose_name_plural = 'Профили пользователей'

    def __str__(self):
        return self.user.username

    def full_name(self):
        parts = [self.user.last_name, self.user.first_name, self.middle_name]
        return ' '.join(filter(None, parts)) or self.user.username

    full_name.short_description = 'Полное имя'


# ========== Модель статуса заказа ==========

class OrderStatus(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name='Название статуса')
    description = models.TextField(blank=True, verbose_name='Описание')

    class Meta:
        verbose_name = 'Статус заказа'
        verbose_name_plural = 'Статусы заказов'

    def __str__(self):
        return self.name


# ========== Модель заказа ==========

class Order(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders', verbose_name='Пользователь')
    status = models.ForeignKey(OrderStatus, on_delete=models.PROTECT, related_name='orders', verbose_name='Статус')
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Общая сумма')
    comment = models.TextField(blank=True, verbose_name='Комментарий к заказу')  # 🔑 ДОБАВЛЕНО
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')

    class Meta:
        verbose_name = 'Заказ'
        verbose_name_plural = 'Заказы'
        ordering = ['-created_at']

    def __str__(self):
        return f"Заказ #{self.id} - {self.user.username}"


# ========== Модель элемента заказа ==========

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items', verbose_name='Заказ')
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='order_items',
        verbose_name='Товар'
    )
    product_name = models.CharField(max_length=255, verbose_name='Название товара')
    product_brand = models.CharField(max_length=100, verbose_name='Бренд товара')
    quantity = models.PositiveIntegerField(default=1, verbose_name='Количество')
    price_at_time = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Цена на момент заказа')

    class Meta:
        verbose_name = 'Элемент заказа'
        verbose_name_plural = 'Элементы заказа'

    def __str__(self):
        return f"{self.product_name} x {self.quantity}"

    @property
    def total_price(self):
        # 🔑 ИСПРАВЛЕНО: проверка на None
        if self.price_at_time is None:
            return Decimal('0.00')
        return self.price_at_time * self.quantity


# ========== Модель отзыва ==========

class Review(models.Model):
    user_name = models.CharField(max_length=100, verbose_name='Имя пользователя')
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='reviews',
        verbose_name='Товар'
    )
    rating = models.PositiveIntegerField(
        choices=[(i, str(i)) for i in range(1, 6)],
        verbose_name='Оценка'
    )
    comment = models.TextField(verbose_name='Комментарий')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')

    class Meta:
        verbose_name = 'Отзыв'
        verbose_name_plural = 'Отзывы'
        ordering = ['-created_at']

    def __str__(self):
        return f"Отзыв от {self.user_name} - {self.rating} звезд"

    def clean(self):
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("SELECT check_profanity(%s)", [self.text])
            if cursor.fetchone()[0]:
                raise ValidationError("Текст содержит нецензурную лексику")


# ========== Модель избранного ==========

class Favorite(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='favorites', verbose_name='Пользователь')
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='favorited_by',
        verbose_name='Товар'
    )
    added_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата добавления')

    class Meta:
        unique_together = ('user', 'product')
        ordering = ['-added_at']
        verbose_name = 'Избранное'
        verbose_name_plural = 'Избранные товары'

    def __str__(self):
        return f"{self.user.username} - {self.product}"


# ========== Модель корзины ==========

class Cart(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='cart', verbose_name='Пользователь')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')

    class Meta:
        verbose_name = 'Корзина'
        verbose_name_plural = 'Корзины'

    def __str__(self):
        return f"Корзина пользователя {self.user.username}"

    @property
    def total_items(self):
        return sum(item.quantity for item in self.items.all())

    @property
    def total_price(self):
        total = Decimal('0.00')
        for item in self.items.all():
            total += item.total_price
        return total

    def can_add_items(self, additional_quantity=1):
        return (self.total_items + additional_quantity) <= 10

    def clear(self):
        self.items.all().delete()


# ========== Модель элемента корзины ==========

class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items', verbose_name='Корзина')
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='cart_items',
        verbose_name='Товар'
    )
    quantity = models.PositiveIntegerField(default=1, verbose_name='Количество')
    added_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата добавления')

    class Meta:
        unique_together = ('cart', 'product')
        verbose_name = 'Элемент корзины'
        verbose_name_plural = 'Элементы корзины'
        ordering = ['-added_at']

    def __str__(self):
        return f"{self.product.name} x {self.quantity}"

    @property
    def product_price(self):
        return self.product.get_final_price()

    @property
    def total_price(self):
        return self.product_price * self.quantity

    def increase_quantity(self, amount=1):
        self.quantity += amount
        self.save()

    def decrease_quantity(self, amount=1):
        if self.quantity > amount:
            self.quantity -= amount
            self.save()
        else:
            self.delete()


# ========== Сигналы ==========

@receiver(post_save, sender=User)
def create_user_cart(sender, instance, created, **kwargs):
    if created:
        Cart.objects.create(user=instance)


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)