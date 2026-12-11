from .settings import *  # noqa: F401,F403

# Lokal ishga tushirish uchun SQLite. Ko'p yozuv bir vaqtda kelganda
# "database is locked" xatoligi chiqmasligi uchun WAL rejimi va kutish vaqti
# qo'shiladi. Productionda config.settings + PostgreSQL ishlatiladi.
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
        'OPTIONS': {'timeout': 30, 'transaction_mode': 'IMMEDIATE'},
        'CONN_MAX_AGE': 0,
    }
}

# Lokal ishga tushirishda Celery worker shart emas — Telegram xabari
# fonda yuboriladi, lekin worker bilan bir xil natija olinadi.
CELERY_TASK_ALWAYS_EAGER = True
