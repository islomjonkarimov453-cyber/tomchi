"""Katalog bo'limlari uchun so'rovlar.

Mahsulotlar sayt va mobil ilovada bir xil tartibda, kategoriya bo'yicha
bo'limlarga guruhlanadi. Natija qisqa vaqt keshlanadi: bosh sahifa yoki API
ga bir vaqtda yuzlab so'rov kelsa ham har safar butun katalog jadvalini
o'qishga majbur bo'lmaydi.
"""

from django.core.cache import cache

from .cache_utils import SECTIONS_CACHE_KEY, cache_timeout
from .models import Product


def grouped_products(limit=8):
    """Har bir faol kategoriya va uning oxirgi mahsulotlarini qaytaradi.

    Bo'sh kategoriyalar tashlab yuboriladi. `limit` — bitta bo'limdagi
    ko'rsatiladigan mahsulotlarning maksimal soni. Bitta so'rov bilan
    ishlaydi (N+1 muammosiz) va natija keshlanadi.
    """

    key = SECTIONS_CACHE_KEY.format(limit=limit)
    cached = cache.get(key)
    if cached is not None:
        return cached

    sections = []
    current = None
    count = 0
    products = (
        Product.objects.filter(category__is_active=True)
        .select_related('category')
        .order_by('category_id', '-created_at')
        .iterator()
    )
    for product in products:
        if current is None or product.category_id != current['category'].id:
            if current is not None and current['products']:
                sections.append(current)
            current = {'category': product.category, 'products': []}
            count = 0
        if count < limit:
            current['products'].append(product)
            count += 1
    if current is not None and current['products']:
        sections.append(current)

    cache.set(key, sections, cache_timeout())
    return sections
