from django.db import models, transaction
from django.db.models import Q
from django.db.models.signals import post_delete
from django.dispatch import receiver
from uuid import uuid4

from django.contrib.auth.models import AbstractUser
from django.contrib.auth import get_user_model

from .translation import localized_field


class User(AbstractUser):
    phone = models.CharField(max_length=150, null= True, blank=True)
    address = models.TextField(null=True, blank=True)
    photo = models.ImageField(upload_to='users', null=True, blank=True)


    class Meta(AbstractUser.Meta):
        swappable = "AUTH_USER_MODEL"




class Code(models.Model):
    code = models.CharField(max_length=150, unique=True, default=uuid4, blank=True, null=True)


    def __str__(self):
        return self.code

    class Meta:
        abstract = True

class Category(models.Model):
    logo = models.ImageField(upload_to='categories')
    name = models.CharField(max_length=150)
    name_ru = models.CharField(max_length=150, blank=True, default='')
    name_en = models.CharField(max_length=150, blank=True, default='')
    is_active = models.BooleanField(default=False,null=True,blank=True)

    @property
    def display_name(self):
        return localized_field(self, 'name')

    def __str__(self):
        return self.name



class Product(Code):
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    image = models.ImageField(upload_to='products')
    name = models.CharField(max_length=150)
    name_ru = models.CharField(max_length=150, blank=True, default='')
    name_en = models.CharField(max_length=150, blank=True, default='')
    description = models.TextField()
    description_ru = models.TextField(blank=True, default='')
    description_en = models.TextField(blank=True, default='')
    price = models.DecimalField(max_digits=10, decimal_places=2)
    discount_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    discount_status = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    count = models.BigIntegerField(default=0)

    @property
    def display_name(self):
        return localized_field(self, 'name')

    @property
    def display_description(self):
        return localized_field(self, 'description')

    def __str__(self):
        return self.name

    class Meta:
        indexes = [
            models.Index(fields=['category', '-created_at'], name='product_cat_recent_idx'),
            models.Index(fields=['price'], name='product_price_idx'),
            models.Index(fields=['discount_status', 'count'], name='product_stock_idx'),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(count__gte=0),
                name='product_count_non_negative',
            ),
        ]


class Banner(models.Model):
    title = models.CharField(max_length=150)
    image = models.ImageField(upload_to='banners')
    description = models.TextField()
    product_1 = models.ForeignKey(Product, on_delete=models.SET_NULL , null=True, blank=True)



CART_STATUS = (
    (1, "Faol savat"),
    (2, "Yig'ilmoqda"),
    (3, "Yo'lda"),
    (4, "Yetkazilgan"),
    (5, "Qaytarilgan"),
    (6, "Bekor qilingan"),
)

class Cart(Code):
    user = models.ForeignKey(get_user_model(), on_delete=models.CASCADE)
    status = models.IntegerField(choices=CART_STATUS, default=1)
    date = models.DateTimeField(auto_now_add=True)
    cancel_reason = models.TextField(blank=True, default='')


    def items_with_product(self):
        """Savat qatorlarini bir marta o'qib, keyingi chaqiruvlarda qayta ishlatadi.

        ``prefetch_related('cartproduct_set__product')`` ishlatilgan bo'lsa
        qo'shimcha so'rov umuman yuborilmaydi. Aks holda mahsulotlar bilan
        birga bitta so'rov qilinadi (N+1 muammosi yo'q).
        """
        items = getattr(self, '_items_with_product_cache', None)
        if items is None:
            prefetched = getattr(self, '_prefetched_objects_cache', {}).get(
                'cartproduct_set'
            )
            if prefetched is not None:
                items = list(prefetched)
            else:
                items = list(
                    self.cartproduct_set.select_related('product').all()
                )
            self._items_with_product_cache = items
        return items

    @property
    def cart_total_price(self):
        return sum(
            (i.total_price for i in self.items_with_product() if i.product_id),
            0,
        )


    @property
    def discount_total_price(self):
        return sum(
            (i.discount_price for i in self.items_with_product() if i.product_id),
            0,
        )

    @property
    def count_product(self):
        return sum(1 for i in self.items_with_product() if i.product_id)

    def __str__(self):
        return f'{self.user} - {self.status}'

    class Meta:
        # Bir foydalanuvchining faqat bitta faol savati bo'lishi kerak.
        # Parallel so'rovlarda dublikat savat yaratilishining oldini oladi.
        constraints = [
            models.UniqueConstraint(
                fields=['user'],
                condition=Q(status=1),
                name='uniq_active_cart_per_user',
            ),
        ]
        indexes = [
            models.Index(fields=['user', 'status', '-date'], name='cart_user_status_idx'),
        ]


class CartProduct(Code):
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE)
    count = models.IntegerField()

    @property
    def total_price(self):
        if not self.product:
            return 0
        if self.product.discount_price:
            return self.product.discount_price * self.count
        return self.product.price * self.count

    @property
    def discount_price(self):
        if not self.product or not self.product.discount_price:
            return 0
        return (self.product.price - self.product.discount_price) * self.count

    class Meta:
        # Bir savatda mahsulot bir martadan ko'p bo'lmasligi kerak.
        constraints = [
            models.UniqueConstraint(
                fields=['cart', 'product'], name='uniq_product_in_cart'
            ),
            models.CheckConstraint(
                condition=Q(count__gt=0),
                name='cart_product_count_positive',
            ),
        ]


class OrderReview(models.Model):
    cart = models.OneToOneField(Cart, on_delete=models.CASCADE, related_name='review')
    user = models.ForeignKey(get_user_model(), on_delete=models.CASCADE)
    rating = models.PositiveSmallIntegerField()
    comment = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.user} - {self.cart.code} - {self.rating}/5'


class WishList(models.Model):
    user = models.ForeignKey(get_user_model(), on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True)
    date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.user} - {self.product}'

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'product'], name='uniq_product_in_wishlist'
            ),
        ]
        indexes = [
            models.Index(fields=['user', '-date'], name='wishlist_user_date_idx'),
        ]




class EnterProduct(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    count = models.IntegerField()
    date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.product} - {self.count}'

    def save(self, *args, **kwargs):
        """Kirim qo'shilganda/tahrirlanganda mahsulot qoldig'ini to'g'ri yangilaydi."""
        with transaction.atomic():
            old = None
            if self.pk:
                old = (
                    EnterProduct.objects.filter(pk=self.pk)
                    .values('product_id', 'count')
                    .first()
                )

            if old is None:
                # Yangi kirim.
                product = Product.objects.get(pk=self.product_id)
                product.count += self.count
                product.save(update_fields=['count'])
            elif old['product_id'] == self.product_id:
                # Xuddi shu mahsulot: eski kirimni olib tashlab, yangisini qo'shamiz.
                product = Product.objects.get(pk=self.product_id)
                product.count = max(0, product.count - old['count'] + self.count)
                product.save(update_fields=['count'])
            else:
                # Mahsulot almashtirilgan: eskisidan qaytarib, yangisiga qo'shamiz.
                old_product = Product.objects.get(pk=old['product_id'])
                old_product.count = max(0, old_product.count - old['count'])
                old_product.save(update_fields=['count'])

                product = Product.objects.get(pk=self.product_id)
                product.count += self.count
                product.save(update_fields=['count'])

            super().save(*args, **kwargs)


@receiver(post_delete, sender=EnterProduct)
def _restore_stock_after_enter_product_delete(sender, instance, **kwargs):
    """Kirim o'chirilganda uning mahsulot qoldig'ini kamaytiradi."""
    if not instance.product_id:
        return
    product = Product.objects.filter(pk=instance.product_id).first()
    if product is not None:
        product.count = max(0, product.count - instance.count)
        product.save(update_fields=['count'])