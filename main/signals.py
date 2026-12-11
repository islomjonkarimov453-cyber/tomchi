"""Model o'zgarganda tarjimalar va kesh yangilanadi.

Tarjima faqat matn maydonlari o'zgarganda yoki obyekt yaratilganda
chaqiriladi. Mahsulot qoldig'ini kamaytirish (``save(update_fields=['count'])``)
endi tarmoq so'roviga sabab bo'lmaydi — bu buyurtma oqimini sekinlashtirgan
asosiy omil edi.
"""

import logging

from django.conf import settings
from django.core.cache import cache
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .cache_utils import invalidate_catalog_cache
from .models import Category, Product, WishList
from .translation import translate_category, translate_product

logger = logging.getLogger(__name__)

PRODUCT_TRANSLATION_FIELDS = {
    'name_ru',
    'name_en',
    'description_ru',
    'description_en',
}
CATEGORY_TRANSLATION_FIELDS = {'name_ru', 'name_en'}
PRODUCT_SOURCE_FIELDS = {'name', 'description'}
CATEGORY_SOURCE_FIELDS = {'name'}


def _should_translate(update_fields, source_fields, translation_fields):
    if not getattr(settings, 'AUTO_TRANSLATE', True):
        return False
    # Yangi obyekt yoki matn o'zgargan: tarjima kerak.
    if update_fields is None:
        return True
    changed = set(update_fields)
    # Faqat tarjima maydonlari qo'lda yozilgan bo'lsa, qayta tarjima qilmaymiz.
    if changed and changed.issubset(translation_fields):
        return False
    # Qoldiq, narx, status kabi maydonlar tarjimaga ta'sir qilmaydi.
    return bool(changed & (source_fields | translation_fields))


@receiver(post_save, sender=Product)
def translate_product_on_save(sender, instance, created, raw=False, update_fields=None, **kwargs):
    invalidate_catalog_cache()
    if raw or not _should_translate(
        update_fields, PRODUCT_SOURCE_FIELDS, PRODUCT_TRANSLATION_FIELDS
    ):
        return
    try:
        translate_product(instance)
    except Exception:  # noqa: BLE001 - mahsulot saqlanishi buzilmasligi kerak
        logger.exception("Mahsulot %s tarjimasida xato.", instance.pk)


@receiver(post_save, sender=Category)
def translate_category_on_save(sender, instance, created, raw=False, update_fields=None, **kwargs):
    invalidate_catalog_cache()
    if raw or not _should_translate(
        update_fields, CATEGORY_SOURCE_FIELDS, CATEGORY_TRANSLATION_FIELDS
    ):
        return
    try:
        translate_category(instance)
    except Exception:  # noqa: BLE001 - kategoriya saqlanishi buzilmasligi kerak
        logger.exception("Kategoriya %s tarjimasida xato.", instance.pk)


@receiver(post_delete, sender=Product)
@receiver(post_delete, sender=Category)
def invalidate_catalog_on_delete(sender, instance, **kwargs):
    invalidate_catalog_cache()


def _wishlist_cache_key(user_id):
    return f'wishlist:count:{user_id}'


@receiver(post_save, sender=WishList)
@receiver(post_delete, sender=WishList)
def invalidate_wishlist_count(sender, instance, **kwargs):
    if instance.user_id:
        cache.delete(_wishlist_cache_key(instance.user_id))
