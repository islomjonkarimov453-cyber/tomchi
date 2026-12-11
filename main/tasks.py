"""Telegram xabarlari uchun bloklanmaydigan navbat.

So'rov jarayoni hech qachon Telegram yoki Redis bilan kutmaydi: xabar vazifasi
kichik navbatga qo'yiladi va alohida fon thread'i uni Celeryga yuboradi.
Celery/Redis ishlamasa, xabar shu threaddan yuboriladi — buyurtma javobi yana
darhol qaytariladi.
"""

import logging
import queue
import sys
import threading

from celery import shared_task
from django.conf import settings
from django.db import close_old_connections

from .models import Cart, CartProduct
from .telegram import send_order_cancel_notification, send_order_notification

logger = logging.getLogger(__name__)

# Navbat to'lganda so'rov bloklanmaydi: xabar tashlab yuborilib, logga yoziladi.
_MAX_PENDING = int(getattr(settings, 'NOTIFICATION_QUEUE_SIZE', 1000))
_pending = queue.Queue(maxsize=max(1, _MAX_PENDING))
_worker_lock = threading.Lock()
_worker = None


@shared_task
def send_order_notification_task(cart_id, item_ids, latitude=None, longitude=None):
    """Celery worker ichida Telegram xabarini yuboradi."""
    close_old_connections()
    try:
        cart = Cart.objects.select_related('user').filter(pk=cart_id).first()
        if cart is None:
            logger.warning("Telegram vazifasi: cart %s topilmadi.", cart_id)
            return False
        items = list(
            CartProduct.objects.filter(pk__in=item_ids).select_related('product')
        )
        return send_order_notification(
            cart,
            items,
            latitude=latitude,
            longitude=longitude,
        )
    finally:
        close_old_connections()


@shared_task
def send_order_cancel_notification_task(cart_id, reason=""):
    """Celery worker ichida buyurtma bekor xabarini yuboradi."""
    close_old_connections()
    try:
        cart = Cart.objects.select_related('user').filter(pk=cart_id).first()
        if cart is None:
            logger.warning("Telegram vazifasi: cart %s topilmadi.", cart_id)
            return False
        return send_order_cancel_notification(cart, reason)
    finally:
        close_old_connections()


def send_notification_now(cart_id, item_ids, latitude=None, longitude=None):
    """Telegram xabarini joriy (fon) jarayonda yuboradi."""
    cart = Cart.objects.select_related('user').filter(pk=cart_id).first()
    if cart is None:
        logger.warning("Telegram uchun cart %s topilmadi.", cart_id)
        return False
    items = CartProduct.objects.filter(pk__in=item_ids).select_related('product')
    return send_order_notification(
        cart,
        items,
        latitude=latitude,
        longitude=longitude,
    )


def send_cancel_notification_now(cart_id, reason=""):
    """Bekor xabarini joriy (fon) jarayonda yuboradi."""
    cart = Cart.objects.select_related('user').filter(pk=cart_id).first()
    if cart is None:
        logger.warning("Telegram uchun cart %s topilmadi.", cart_id)
        return False
    return send_order_cancel_notification(cart, reason)


def _in_test_run():
    return 'test' in sys.argv or 'pytest' in sys.modules


def _worker_loop():
    while True:
        job = _pending.get()
        try:
            job()
        except Exception:  # noqa: BLE001 - fon vazifasi hech qachon o'lmaydi
            logger.exception("Fon xabarini yuborishda xato.")
        finally:
            _pending.task_done()


def _ensure_worker():
    global _worker
    if _worker is not None and _worker.is_alive():
        return
    with _worker_lock:
        if _worker is None or not _worker.is_alive():
            _worker = threading.Thread(
                target=_worker_loop, name='tomchi-notifications', daemon=True
            )
            _worker.start()


def _submit(job):
    """So'rovni navbatga qo'yadi; hech qachon kutmaydi va xato tashlamaydi."""
    if _in_test_run():
        return False
    try:
        _ensure_worker()
        _pending.put_nowait(job)
        return True
    except Exception:  # noqa: BLE001 - navbat to'lsa ham buyurtma buzilmaydi
        logger.warning("Telegram navbati band, xabar o'tkazib yuborildi.")
        return False


def _dispatch_order(cart_id, item_ids, latitude, longitude):
    close_old_connections()
    try:
        if getattr(settings, 'CELERY_TASK_ALWAYS_EAGER', False):
            # Lokal muhitda worker yo'q — vazifani shu (fon) threadda bajaramiz.
            send_order_notification_task(cart_id, item_ids, latitude, longitude)
            return
        try:
            send_order_notification_task.apply_async(
                args=(cart_id, list(item_ids), latitude, longitude),
                retry=False,
            )
            return
        except Exception:  # noqa: BLE001 - broker o'chiq bo'lishi normal holat
            logger.exception(
                "Celeryga vazifa qo'shilmadi. Telegram to'g'ridan-to'g'ri yuboriladi."
            )
        send_notification_now(
            cart_id, item_ids, latitude=latitude, longitude=longitude
        )
    finally:
        close_old_connections()


def _dispatch_cancel(cart_id, reason):
    close_old_connections()
    try:
        if getattr(settings, 'CELERY_TASK_ALWAYS_EAGER', False):
            send_order_cancel_notification_task(cart_id, reason)
            return
        try:
            send_order_cancel_notification_task.apply_async(
                args=(cart_id, reason), retry=False
            )
            return
        except Exception:  # noqa: BLE001
            logger.exception(
                "Celeryga bekor vazifasi qo'shilmadi. To'g'ridan-to'g'ri yuboriladi."
            )
        send_cancel_notification_now(cart_id, reason)
    finally:
        close_old_connections()


def queue_order_notification(cart_id, item_ids, latitude=None, longitude=None):
    """Xabarni navbatga qo'yadi va darhol qaytadi."""
    return _submit(
        lambda: _dispatch_order(
            cart_id, list(item_ids), latitude, longitude
        )
    )


def queue_cancel_notification(cart_id, reason=""):
    """Bekor xabarini navbatga qo'yadi va darhol qaytadi."""
    return _submit(lambda: _dispatch_cancel(cart_id, reason))
