"""PythonAnywhere uchun sozlamalar.

PythonAnywhere bepul/oddiy tarifida:
- SQLite ishlatiladi (PostgreSQL/Redis odatda yo'q);
- alohida Celery worker yo'q, shuning uchun fon vazifalar eager rejimda;
- statik fayllar Web tab orqali /static/ va /media/ ga map qilinadi.
"""

from .settings import *  # noqa: F401,F403

# PythonAnywhere'da odatda SQLite qulay.
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
        'OPTIONS': {'timeout': 30, 'transaction_mode': 'IMMEDIATE'},
        'CONN_MAX_AGE': 0,
    }
}

# Worker yo'q muhit uchun.
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = False

# Tashqi tarjima API'lari cheklangan bo'lishi mumkin.
AUTO_TRANSLATE = os.getenv('AUTO_TRANSLATE', '0') == '1'

# Xavfsizlik (DEBUG=0 bo'lsa settings.py ning o'zi ham cookie/HSTS ni yoqadi).
SECURE_SSL_REDIRECT = os.getenv('SECURE_SSL_REDIRECT', '1') == '1'
