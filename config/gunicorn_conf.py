"""Gunicorn sozlamalari: ko'p so'rovni parallel qayta ishlash.

Ishlatish::

    gunicorn config.wsgi:application -c config/gunicorn_conf.py

``WEB_CONCURRENCY`` va ``WEB_THREADS`` muhit o'zgaruvchilari bilan resurslarga
qarab sozlash mumkin. Har bir ishchi o'z ulanishlarini saqlaydi, shuning uchun
PostgreSQL bilan birga ishlatish shart (SQLite ko'p yozuvda qulflanadi).
"""

import os


def _int(name, default, minimum=1):
    try:
        return max(minimum, int(os.getenv(name, default)))
    except (TypeError, ValueError):
        return default


# Bir nechta jarayon + har birida bir nechta thread: sekin Telegram yoki DB
# so'rovi boshqa foydalanuvchilarni kutishga majbur qilmaydi.
workers = _int('WEB_CONCURRENCY', 2)
worker_class = 'gthread'
threads = _int('WEB_THREADS', 4)
worker_connections = _int('WEB_CONNECTIONS', 200)
backlog = 2048

timeout = _int('WEB_TIMEOUT', 30)
graceful_timeout = _int('WEB_GRACEFUL_TIMEOUT', 30)
keepalive = 5

# Uzoq ishlaydigan jarayonlarning xotira sizishini oldini oladi.
max_requests = _int('WEB_MAX_REQUESTS', 1000)
max_requests_jitter = _int('WEB_MAX_REQUESTS_JITTER', 100)

preload_app = True
daemon = False
accesslog = None
errorlog = '-'
loglevel = os.getenv('WEB_LOG_LEVEL', 'warning')
