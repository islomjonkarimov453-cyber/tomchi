"""Katalog keshi bilan bog'liq yordamchilar.

Alohida faylda bo'lishi sababi: ``models.py`` -> ``translation.py`` ->
``selectors.py`` -> ``models.py`` aylanma importining oldini olish.
"""

import os

from django.conf import settings
from django.core.cache import cache

SECTIONS_CACHE_KEY = 'catalog:sections:{limit}'
CACHE_TIMEOUT = int(os.getenv('CATALOG_CACHE_SECONDS', '60'))
_KNOWN_LIMITS = (8, 12, 24)


def cache_timeout():
    return getattr(settings, 'CATALOG_CACHE_SECONDS', CACHE_TIMEOUT)


def invalidate_catalog_cache():
    """Mahsulot/kategoriya o'zgarganda katalog bo'limlari keshini tozalaydi."""
    try:
        cache.delete_pattern('catalog:sections:*')  # django-redis va boshqalar
    except AttributeError:
        cache.delete_many(
            [SECTIONS_CACHE_KEY.format(limit=n) for n in _KNOWN_LIMITS]
        )
