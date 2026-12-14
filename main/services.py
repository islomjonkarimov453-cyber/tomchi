"""Savat va buyurtmalar uchun atomar, parallel so'rovlarga chidamli amallar.

Bu yerda bajariladigan operatsiyalar bir tranzaksiyada va iloji boricha
``SELECT ... FOR UPDATE`` bilan qulflanadi. Natijada bir foydalanuvchi bir
vaqtda bir nechta so'rov yuborsa ham:

* faqat bitta faol savat yaratiladi;
* savatdagi mahsulot dublikatlanmaydi;
* buyurtma ikki marta rasmiylashtirilmaydi va zaxira ikki marta kamaymaydi;
* buyurtmani ikki marta bekor qilish zaxirani ikki marta qaytarmaydi.
"""

import logging
import time
from functools import wraps

from django.db import IntegrityError, OperationalError, transaction
from django.db.models import F

from .models import Cart, CartProduct, Product, WishList
from .tasks import queue_cancel_notification, queue_order_notification

logger = logging.getLogger(__name__)

CANCELLABLE_STATUSES = (2, 3)


def retry_on_db_lock(func):
    """SQLite’da yozuv qulflangan bo'lsa, tranzaksiyani qaytadan bajaradi.

    PostgreSQL’da bunday holat deyarli yuz bermaydi (qator darajasidagi
    qulflar bor), lekin lokal SQLite uchun bu qo'shimcha himoya.
    """

    @wraps(func)
    def wrapper(*args, **kwargs):
        for attempt in range(5):
            try:
                return func(*args, **kwargs)
            except OperationalError as exc:
                if 'locked' not in str(exc).lower() or attempt == 4:
                    raise
                logger.warning(
                    "Ma'lumotlar bazasi band, qayta urinish: %s", attempt + 1
                )
                time.sleep(0.02 * (attempt + 1))
        return None

    return wrapper


class OrderError(Exception):
    """Foydalanuvchiga ko'rsatish uchun xavfsiz xato xabari."""

    def __init__(self, message, code='error', order=None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.order = order


@retry_on_db_lock
def get_or_create_active_cart(user):
    """Foydalanuvchining yagona faol savatini qaytaradi (race-safe)."""
    for _ in range(3):
        cart = Cart.objects.filter(user=user, status=1).first()
        if cart is not None:
            return cart
        try:
            with transaction.atomic():
                return Cart.objects.create(user=user, status=1)
        except IntegrityError:
            # Boshqa so'rov bir vaqtda yaratib bo'lgan — qayta o'qiymiz.
            continue
    cart = Cart.objects.filter(user=user, status=1).first()
    if cart is None:
        raise OrderError('Faol savat yaratilmadi.', code='cart_error')
    return cart


@retry_on_db_lock
def add_to_cart(cart, product, count):
    """Mahsulotni savatga qo'shadi yoki mavjud qator sonini oshiradi.

    Savatga qo'shishda qoldiq tekshiriladi: foydalanuvchi omborda boridan
    ko'proq mahsulot qo'sha olmaydi. Yakuniy nazorat checkout paytida yana
    bajariladi (parallel buyurtmalar uchun).
    """

    if count is None or int(count) < 1:
        raise OrderError("Mahsulot soni kamida 1 bo'lishi kerak.", code='bad_count')
    count = int(count)

    for _ in range(3):
        try:
            with transaction.atomic():
                # Qoldiq o'zgarishini qulflaymiz (PostgreSQL'da samarali).
                locked_product = Product.objects.select_for_update().get(pk=product.pk)
                item = (
                    CartProduct.objects.select_for_update()
                    .filter(cart=cart, product=product)
                    .order_by('pk')
                    .first()
                )
                current = item.count if item is not None else 0
                if current + count > locked_product.count:
                    available = max(0, locked_product.count - current)
                    raise OrderError(
                        f"{locked_product.name} uchun omborda {available} ta qoldi.",
                        code='no_stock',
                    )
                if item is None:
                    CartProduct.objects.create(
                        cart=cart, product=product, count=count
                    )
                    return True
                item.count += count
                item.save(update_fields=['count'])
                return False
        except IntegrityError:
            # Parallel yaratish: qayta urinish mavjud qatorni topadi.
            continue
    return False


@retry_on_db_lock
def add_to_wishlist(user, product):
    """Saqlanganlar ro'yxatiga qo'shadi; dublikat xatosini yutadi."""
    for _ in range(3):
        try:
            item, created = WishList.objects.get_or_create(
                user=user, product=product
            )
            return item, created
        except IntegrityError:
            continue
    item = WishList.objects.filter(user=user, product=product).first()
    return item, False


@retry_on_db_lock
def place_order(*, user, cart=None, cart_code=None, latitude=None, longitude=None):
    """Savatni buyurtmaga aylantiradi.

    Qaytaradi: ``(cart, already_processed)``. Ikkinchi qiymat ``True`` bo'lsa,
    bu so'rov oldingi buyurtmaning takroriy yuborilishi (double-click) — xato
    o'rniga mavjud buyurtma qaytariladi.
    """

    with transaction.atomic():
        lookup = Cart.objects.select_for_update().filter(user=user, status=1)
        if cart is not None:
            locked = lookup.filter(pk=cart.pk).first()
        elif cart_code is not None:
            locked = lookup.filter(code=cart_code).first()
        else:
            locked = lookup.first()

        if locked is None:
            # Takroriy so'rov: faol savat yo'q, lekin yaqinda buyurtma bor.
            last_order = (
                Cart.objects.filter(user=user)
                .exclude(status=1)
                .order_by('-date', '-pk')
                .first()
            )
            if last_order is not None:
                return last_order, True
            raise OrderError('Faol savat topilmadi.', code='no_cart')

        items = list(CartProduct.objects.filter(cart=locked).select_related('product'))
        if not items:
            raise OrderError("Savat bo'sh.", code='empty_cart')

        item_ids = []
        for item in items:
            if item.product_id is None:
                continue
            # Shartli UPDATE: zaxira yetarli bo'lsagina kamaytiriladi.
            # Parallel buyurtmalar bir qatorni qulflab ketadi, shuning uchun
            # hech qachon manfiy qoldiq yoki "yo'qotilgan yangilash" bo'lmaydi.
            updated = Product.objects.filter(
                pk=item.product_id, count__gte=item.count
            ).update(count=F('count') - item.count)
            if not updated:
                raise OrderError(
                    f"{item.product.name} mahsuloti yetarli emas.",
                    code='no_stock',
                )
            item_ids.append(item.pk)

        locked.status = 2
        locked.save(update_fields=['status'])

        if item_ids:
            transaction.on_commit(
                lambda: queue_order_notification(
                    locked.pk, item_ids, latitude=latitude, longitude=longitude
                ),
                robust=True,
            )

    return locked, False


@retry_on_db_lock
def cancel_order(*, user, cart_code=None, cart=None, reason=''):
    """Buyurtmani bekor qilib, zaxirani bir marta qaytaradi."""

    with transaction.atomic():
        if cart is not None:
            locked = Cart.objects.select_for_update().filter(
                pk=cart.pk, user=user
            ).first()
        else:
            locked = Cart.objects.select_for_update().filter(
                code=cart_code, user=user
            ).first()

        if locked is None:
            raise OrderError('Buyurtma topilmadi.', code='not_found')

        # Ikkinchi marta bekor qilish — muvaffaqiyatli hisoblanadi, lekin
        # zaxira qayta qo'shilmaydi.
        if locked.status == 6:
            return locked, True

        if locked.status not in CANCELLABLE_STATUSES:
            raise OrderError(
                "Bu buyurtmani bekor qilib bo'lmaydi.", code='not_cancellable'
            )

        items = list(CartProduct.objects.filter(cart=locked).values_list('product_id', 'count'))
        for product_id, count in items:
            if product_id is not None:
                Product.objects.filter(pk=product_id).update(
                    count=F('count') + count
                )

        locked.status = 6
        locked.cancel_reason = reason or ''
        locked.save(update_fields=['status', 'cancel_reason'])

        transaction.on_commit(
            lambda: queue_cancel_notification(locked.pk, reason or ''),
            robust=True,
        )

    return locked, False
