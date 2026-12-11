# Ko'p foydalanuvchi va ko'p so'rov uchun ishlash sxemasi

Loyiha endi bitta so'rovni ketma-ket kutib turadigan oddiy Django serveri
emas. Quyidagi o'zgarishlar "sayt qatib qoladi / sekinlashadi / xato beradi"
muammolarining asosiy sabablarini yo'q qiladi.

## Topilgan muammolar va yechimlar

| Muammo | Yechim |
| --- | --- |
| `gunicorn` bitta ishchi bilan ishga tushardi, barcha so'rov navbatda kutardi | `config/gunicorn_conf.py`: 2 jarayon × 4 thread, keepalive, timeout, thread/ulanganlar soni sozlanadi |
| Productionda SQLite ishlatilardi (ko'p yozuvda `database is locked`) | `render.yaml` PostgreSQL + Redis; SQLite faqat lokal, WAL + `IMMEDIATE` + qulflashda qayta urinish |
| Buyurtmadan keyin Telegram API so'rovi javobni 6+ soniya ushlab turardi | `main/tasks.py`: xabar navbatga qo'yiladi, fon thread'i Celeryga yuboradi; broker yo'q bo'lsa ham so'rov kutmaydi |
| `product.save(update_fields=['count'])` har safar Google Translate'ga 4 ta so'rov yubordi | `main/signals.py`: tarjima faqat yaratish/matn o'zgarishi holatida; qoldiq yangilash tarjimaga sabab bo'lmaydi |
| Bir foydalanuvchining bir nechta faol savati / dublikat mahsulotlari yaratilar edi | DB darajasida `UniqueConstraint` + `get_or_create_active_cart` qayta urinish bilan |
| Ikki marta checkout → zaxira ikki marta kamaygan; ikki marta cancel → ikki marta qaytgan | `main/services.py`: `SELECT ... FOR UPDATE`, shartli `UPDATE ... WHERE count >= n`, idempotent javob |
| Har bosh sahifada butun katalog qayta o'qilar, har sahifada wishlist soni uchun alohida so'rov bor edi | Katalog bo'limlari va wishlist soni keshlanadi; o'zgarishda kesh bekor qilinadi |
| Savat summalari bir nechta SQL so'rovi bilan hisoblanardi (N+1) | `Cart.items_with_product()` + serializer kesh + `prefetch_related` |
| API cheklov yo'q edi | Anon/user/auth uchun cheklovlar; auth uchun alohida qattiq cheklov |
| `Accept-Language` middleware threadda tilni o'chirmagan | `finally: translation.deactivate()` — gthread threadlari qayta ishlatilganda noto'g'ri til chiqmaydi |

## Ishga tushirish

### Production (Render)

`render.yaml` blueprint'i quyidagilarni yaratadi:

- `tomchi` — veb xizmat (`gunicorn -c config/gunicorn_conf.py`)
- `tomchi-worker` — Celery worker (Telegram xabarlari)
- `tomchi-db` — PostgreSQL
- `tomchi-redis` — umumiy kesh va Celery broker

`DATABASE_URL` va `REDIS_URL` xizmatlardan avtomatik olinadi; `config/settings.py`
ularni o'zi tanib, qolgan sozlamalarni to'ldiradi. `collectstatic` build
bosqichida bajariladi, shuning uchun `DEBUG=0` bilan static fayllar yo'qolmaydi.

### Lokal

```bash
cp .env.example .env
python manage.py migrate
python manage.py runserver
```

Yoki productionga yaqin rejimda:

```bash
python manage.py collectstatic --noinput
gunicorn config.wsgi:application -c config/gunicorn_conf.py --bind 0.0.0.0:8000
```

`config/settings_sqlite.py` lokal SQLite uchun ishlatiladi: `db.sqlite3` uchun
WAL rejimi, 30 soniyalik `busy_timeout`, `BEGIN IMMEDIATE` va qulflashda qayta
urinish yoqilgan. Lekin haqiqiy ko'p foydalanuvchi yuki uchun **PostgreSQL
shart** — SQLite yozuvlari bitta faylga seriallashadi.

## Yuklamani tekshirish

```bash
python scripts/load_test.py --base http://127.0.0.1:8000 --requests 500 --workers 40
```

Misol natija (lokal gunicorn, 500 so'rov / 40 parallel oqim):

```text
So'rovlar: 500 (parallel: 40)
Statuslar: {200: 500}
O'rtacha: 0.080s · p95: 0.151s
Barcha so'rovlar muvaffaqiyatli (0 xato).
```

`python manage.py test main` — 14 ta test, jumladan parallel yaratish, ikki
marta checkout/cancel, veb oqimi va katalog keshi tekshiruvi.

## Sozlanadigan o'zgaruvchilar

| O'zgaruvchi | Standart | Ma'nasi |
| --- | --- | --- |
| `WEB_CONCURRENCY` | `2` | gunicorn jarayonlari soni |
| `WEB_THREADS` | `4` | har jarayondagi threadlar soni |
| `WEB_TIMEOUT` | `30` | bitta so'rovning maksimal vaqti (soniya) |
| `CATALOG_CACHE_SECONDS` | `60` | katalog bo'limlari kesh vaqti |
| `REDIS_URL` | yo'q | umumiy kesh + broker (Renderda avtomatik) |
| `RATE_ANON` / `RATE_USER` | `1000/min` / `1200/min` | API so'rov cheklovi |
| `RATE_AUTH` | `10/min` | login/register cheklovi |
| `AUTO_TRANSLATE` | `1` | matn o'zgarganda avtomatik tarjima |

Server resurslariga qarab `WEB_CONCURRENCY` va `WEB_THREADS` ni oshirish
mumkin (CPU × 2 atrofida boshlash tavsiya etiladi). PostgreSQL ulanishlari
`CONN_MAX_AGE=60` bilan qayta ishlatiladi.
