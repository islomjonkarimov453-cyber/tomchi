# Tomchi — PythonAnywhere'ga joylash

Bu loyiha PythonAnywhere'ga mos (Python/Django). SQLite bilan ishlaydi, PostgreSQL shart emas.

## 1. Kodni yuklash

PythonAnywhere **Bash** konsolida:

```bash
git clone https://github.com/islomjonkarimov453-cyber/tomchi.git
cd tomchi
python3.10 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements-pythonanywhere.txt
```

> Agar PythonAnywhere'da boshqa Python versiyasi bo'lsa, shu versiyani ishlating (masalan `python3.12`).

## 2. Muhit o'zgaruvchilari

Loyiha ildizida `.env` yarating (bu fayl Git'ga kirmaydi):

```env
DJANGO_SETTINGS_MODULE=config.settings_pythonanywhere
SECRET_KEY=judayam-uzun-va-maxfiy-kalit-qoying
DEBUG=0
ALLOWED_HOSTS=YOURUSERNAME.pythonanywhere.com
CSRF_TRUSTED_ORIGINS=https://YOURUSERNAME.pythonanywhere.com
AUTO_TRANSLATE=0
```

`YOURUSERNAME` o'rniga PythonAnywhere loginingizni yozing.

Eslatma: bepul tarifda tashqi internet cheklangan bo'lishi mumkin, shuning uchun `AUTO_TRANSLATE=0` qoldiring. Mahsulot tarjimalari seed faylda tayyor.

## 3. Baza va statik fayllar

```bash
source .venv/bin/activate
cd ~/tomchi
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py createsuperuser
python populate_db.py
```

`populate_db.py` katalogni real mahsulotlar, kategoriyalar va bannerlar bilan to'ldiradi (rasmlar `media/` ga yoziladi).

## 4. Web app sozlash

PythonAnywhere panelida: **Web** -> **Add a new web app** -> **Manual configuration** -> Python versiyasi.

### WSGI fayli

Web tab'dagi WSGI configuration faylini ochib, ichini quyidagiga almashtiring:

```python
import os
import sys
from pathlib import Path

path = '/home/YOURUSERNAME/tomchi'
if path not in sys.path:
    sys.path.insert(0, path)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings_pythonanywhere')

# .env ni yuklash
env_path = Path(path) / '.env'
if env_path.exists():
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        os.environ.setdefault(key.strip(), value.strip())

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

### Virtualenv

Web tab'da **Virtualenv** maydoniga:

```text
/home/YOURUSERNAME/tomchi/.venv
```

### Static / Media

Web tab'da **Static files** bo'limiga qo'shing:

| URL | Directory |
|---|---|
| `/static/` | `/home/YOURUSERNAME/tomchi/staticfiles` |
| `/media/` | `/home/YOURUSERNAME/tomchi/media` |

## 5. Ishga tushirish

Web tab'da **Reload** tugmasini bosing.

Tekshirish:
- `https://YOURUSERNAME.pythonanywhere.com/` — sayt
- `https://YOURUSERNAME.pythonanywhere.com/admin/` — admin
- `https://YOURUSERNAME.pythonanywhere.com/api/` — API
- `https://YOURUSERNAME.pythonanywhere.com/swagger/` — Swagger

## 6. Yangilash (keyingi deploy)

```bash
cd ~/tomchi
source .venv/bin/activate
git pull
pip install -r requirements-pythonanywhere.txt
python manage.py migrate
python manage.py collectstatic --noinput
```

So'ng Web tab'da **Reload**.

## Muhim eslatmalar

- PythonAnywhere bepul tarifida **Redis/Celery worker** ishlamaydi. Shu sababli `settings_pythonanywhere.py` Telegram/xabarlarni fon thread orqali yuboradi (`CELERY_TASK_ALWAYS_EAGER=1`).
- Bepul tarifda tashqi SMTP/ba'zi API'lar cheklangan bo'lishi mumkin. Telegram tokenlari ishlashi uchun PA whitelist/paid tarif talab qilinishi mumkin; ishlamasa buyurtma baribir saqlanadi (xato faqat logga yoziladi).
- `db.sqlite3` va `media/` serverda saqlanadi. Kodni yangilaganda `git pull` ularni o'chirmaydi.
- Agar domeningiz HTTPS bo'lsa, `.env` dagi `CSRF_TRUSTED_ORIGINS` to'g'ri bo'lishi shart.
