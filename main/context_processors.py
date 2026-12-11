from django.core.cache import cache

from .models import WishList

CACHE_SECONDS = 60


def wishlist_count(request):
    """Har sahifadagi sevimlilar soni: foydalanuvchi uchun keshlanadi."""
    user = getattr(request, 'user', None)
    if user is None or not user.is_authenticated:
        return {'wishlist_count': 0}

    key = f'wishlist:count:{user.pk}'
    count = cache.get(key)
    if count is None:
        count = WishList.objects.filter(user=user).count()
        cache.set(key, count, CACHE_SECONDS)
    return {'wishlist_count': count}
