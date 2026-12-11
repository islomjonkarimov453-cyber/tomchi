from django.apps import AppConfig
from django.db.backends.signals import connection_created


def _configure_sqlite_connection(sender, connection, **kwargs):
    """SQLite’da WAL rejimi: o'qish va yozish bir-birini bloklamaydi."""
    if connection.vendor != 'sqlite':
        return
    with connection.cursor() as cursor:
        cursor.execute('PRAGMA journal_mode=WAL')
        cursor.execute('PRAGMA busy_timeout=30000')


class MainConfig(AppConfig):
    name = 'main'
    verbose_name = "Do‘kon"

    def ready(self):
        from . import signals  # noqa: F401 - signallarni ro'yxatdan o'tkazadi

        connection_created.connect(
            _configure_sqlite_connection,
            dispatch_uid='tomchi_sqlite_wal',
        )
