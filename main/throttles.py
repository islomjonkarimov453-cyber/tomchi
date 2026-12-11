from rest_framework.throttling import ScopedRateThrottle


class AuthRateThrottle(ScopedRateThrottle):
    """Login/register so'rovlarini soniyada emas, daqiqada cheklaydi.

    ``DEFAULT_THROTTLE_RATES['auth']`` (``RATE_AUTH``) bilan sozlanadi.
    """

    scope = 'auth'
