import os
import django
from decimal import Decimal

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings_sqlite')
# Seed vaqtida tashqi tarjima API'siga bog'lanib turmaymiz.
os.environ.setdefault('AUTO_TRANSLATE', '0')

django.setup()

from django.core.files.base import ContentFile
from django.db import transaction

from main.models import Banner, Category, EnterProduct, Product


MEDIA_ROOT = os.path.join(os.path.dirname(__file__), 'media')


def ensure_media_dirs():
    for name in ('products', 'categories', 'banners'):
        os.makedirs(os.path.join(MEDIA_ROOT, name), exist_ok=True)


def svg_file(filename, title, subtitle='', accent='#0f766e', bg='#f3fbf9', icon='bottle'):
    icons = {
        'bottle': """
          <g transform='translate(320 170)'>
            <rect x='52' y='0' rx='10' width='56' height='46' fill='#d8ebe7' stroke='{accent}' stroke-width='6'/>
            <rect x='38' y='38' rx='22' width='84' height='70' fill='#ffffff' stroke='{accent}' stroke-width='6'/>
            <path d='M20 120 C10 150 0 190 0 250 C0 340 36 390 80 390 C124 390 160 340 160 250 C160 190 150 150 140 120 Z' fill='url(#g1)' stroke='{accent}' stroke-width='6'/>
            <ellipse cx='80' cy='220' rx='48' ry='64' fill='rgba(255,255,255,0.35)'/>
            <rect x='30' y='250' rx='10' width='100' height='58' fill='rgba(255,255,255,0.82)'/>
            <text x='80' y='286' text-anchor='middle' font-size='18' font-family='Arial,sans-serif' font-weight='700' fill='{accent}'>TOMCHI</text>
          </g>
        """,
        'foam': """
          <g transform='translate(310 150)'>
            <rect x='56' y='0' rx='8' width='48' height='40' fill='{accent}'/>
            <path d='M44 40 h72 l10 30 h-92 z' fill='#d8ebe7' stroke='{accent}' stroke-width='6'/>
            <path d='M30 82 C18 120 8 170 8 250 C8 345 45 400 90 400 C135 400 172 345 172 250 C172 170 162 120 150 82 Z' fill='url(#g1)' stroke='{accent}' stroke-width='6'/>
            <circle cx='48' cy='190' r='18' fill='rgba(255,255,255,0.35)'/>
            <circle cx='132' cy='150' r='10' fill='rgba(255,255,255,0.28)'/>
            <rect x='38' y='255' rx='12' width='104' height='62' fill='rgba(255,255,255,0.85)'/>
            <text x='90' y='293' text-anchor='middle' font-size='18' font-family='Arial,sans-serif' font-weight='700' fill='{accent}'>TOMCHI</text>
          </g>
        """,
        'jar': """
          <g transform='translate(300 200)'>
            <rect x='28' y='0' rx='12' width='144' height='42' fill='#d8ebe7' stroke='{accent}' stroke-width='6'/>
            <path d='M10 52 C10 30 30 18 60 18 H140 C170 18 190 30 190 52 V250 C190 315 155 350 100 350 C45 350 10 315 10 250 Z' fill='url(#g1)' stroke='{accent}' stroke-width='6'/>
            <rect x='40' y='170' rx='12' width='120' height='68' fill='rgba(255,255,255,0.84)'/>
            <text x='100' y='212' text-anchor='middle' font-size='20' font-family='Arial,sans-serif' font-weight='700' fill='{accent}'>TOMCHI</text>
          </g>
        """,
        'can': """
          <g transform='translate(325 160)'>
            <ellipse cx='75' cy='22' rx='75' ry='22' fill='#d8ebe7' stroke='{accent}' stroke-width='6'/>
            <rect x='0' y='22' width='150' height='340' rx='18' fill='url(#g1)' stroke='{accent}' stroke-width='6'/>
            <ellipse cx='75' cy='362' rx='75' ry='22' fill='{accent}' opacity='0.15'/>
            <rect x='25' y='170' rx='12' width='100' height='72' fill='rgba(255,255,255,0.84)'/>
            <text x='75' y='214' text-anchor='middle' font-size='18' font-family='Arial,sans-serif' font-weight='700' fill='{accent}'>TOMCHI</text>
          </g>
        """,
        'kids': """
          <g transform='translate(305 165)'>
            <rect x='64' y='0' rx='10' width='62' height='40' fill='#ffd166' stroke='{accent}' stroke-width='6'/>
            <path d='M40 40 h110 l18 45 h-146 z' fill='#fff3bf' stroke='{accent}' stroke-width='6'/>
            <path d='M18 100 C8 140 0 185 0 255 C0 345 40 400 95 400 C150 400 190 345 190 255 C190 185 182 140 172 100 Z' fill='url(#g1)' stroke='{accent}' stroke-width='6'/>
            <circle cx='95' cy='210' r='44' fill='rgba(255,255,255,0.45)'/>
            <circle cx='78' cy='200' r='6' fill='{accent}'/>
            <circle cx='112' cy='200' r='6' fill='{accent}'/>
            <path d='M80 228 Q95 240 110 228' fill='none' stroke='{accent}' stroke-width='5' stroke-linecap='round'/>
            <text x='95' y='320' text-anchor='middle' font-size='18' font-family='Arial,sans-serif' font-weight='700' fill='{accent}'>TOMCHI</text>
          </g>
        """,
        'set': """
          <g transform='translate(170 210)'>
            <rect x='0' y='120' rx='18' width='460' height='170' fill='url(#g1)' stroke='{accent}' stroke-width='6'/>
            <rect x='35' y='155' rx='10' width='390' height='70' fill='rgba(255,255,255,0.82)'/>
            <text x='230' y='198' text-anchor='middle' font-size='24' font-family='Arial,sans-serif' font-weight='700' fill='{accent}'>TOMCHI GIFT SET</text>
            <g transform='translate(70 -70)'>
              <rect x='30' y='0' rx='8' width='30' height='28' fill='#d8ebe7' stroke='{accent}' stroke-width='4'/>
              <path d='M10 35 C5 55 0 80 0 120 C0 170 20 195 45 195 C70 195 90 170 90 120 C90 80 85 55 80 35 Z' fill='#ffffff' stroke='{accent}' stroke-width='4'/>
            </g>
            <g transform='translate(185 -95) scale(1.05)'>
              <rect x='30' y='0' rx='8' width='30' height='28' fill='#d8ebe7' stroke='{accent}' stroke-width='4'/>
              <path d='M10 35 C5 55 0 80 0 120 C0 170 20 195 45 195 C70 195 90 170 90 120 C90 80 85 55 80 35 Z' fill='#e8f7f4' stroke='{accent}' stroke-width='4'/>
            </g>
            <g transform='translate(300 -70)'>
              <rect x='30' y='0' rx='8' width='30' height='28' fill='#d8ebe7' stroke='{accent}' stroke-width='4'/>
              <path d='M10 35 C5 55 0 80 0 120 C0 170 20 195 45 195 C70 195 90 170 90 120 C90 80 85 55 80 35 Z' fill='#ffffff' stroke='{accent}' stroke-width='4'/>
            </g>
          </g>
        """,
    }
    icon_svg = icons.get(icon, icons['bottle']).format(accent=accent)
    safe_title = (title or 'Tomchi').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    safe_sub = (subtitle or '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    svg = f"""<svg xmlns='http://www.w3.org/2000/svg' width='800' height='800' viewBox='0 0 800 800' role='img' aria-label='{safe_title}'>
  <defs>
    <linearGradient id='bg' x1='0' y1='0' x2='1' y2='1'>
      <stop offset='0%' stop-color='{bg}'/>
      <stop offset='100%' stop-color='#ffffff'/>
    </linearGradient>
    <linearGradient id='g1' x1='0' y1='0' x2='0' y2='1'>
      <stop offset='0%' stop-color='{accent}' stop-opacity='0.92'/>
      <stop offset='100%' stop-color='{accent}' stop-opacity='0.68'/>
    </linearGradient>
  </defs>
  <rect width='800' height='800' fill='url(#bg)'/>
  <circle cx='650' cy='120' r='160' fill='{accent}' fill-opacity='0.06'/>
  <circle cx='120' cy='700' r='180' fill='{accent}' fill-opacity='0.05'/>
  <text x='400' y='92' text-anchor='middle' font-size='28' font-family='Arial,sans-serif' font-weight='700' letter-spacing='8' fill='{accent}'>TOMCHI</text>
  {icon_svg}
  <text x='400' y='700' text-anchor='middle' font-size='34' font-family='Arial,sans-serif' font-weight='700' fill='#163235'>{safe_title}</text>
  <text x='400' y='740' text-anchor='middle' font-size='22' font-family='Arial,sans-serif' fill='#5c7075'>{safe_sub}</text>
</svg>"""
    return ContentFile(svg.encode('utf-8'), name=filename)


def category_svg(filename, title, accent='#0f766e'):
    safe_title = (title or '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    svg = f"""<svg xmlns='http://www.w3.org/2000/svg' width='600' height='600' viewBox='0 0 600 600'>
  <defs>
    <linearGradient id='bg' x1='0' y1='0' x2='1' y2='1'>
      <stop offset='0%' stop-color='{accent}' stop-opacity='0.14'/>
      <stop offset='100%' stop-color='#ffffff'/>
    </linearGradient>
  </defs>
  <rect width='600' height='600' rx='48' fill='url(#bg)'/>
  <circle cx='300' cy='250' r='130' fill='{accent}' fill-opacity='0.12'/>
  <path d='M300 145c48 64 84 112 84 156a84 84 0 1 1-168 0c0-44 36-92 84-156z' fill='{accent}'/>
  <path d='M270 292c10 18 20 26 38 26 26 0 42-18 42-46' fill='none' stroke='#ffffff' stroke-width='10' stroke-linecap='round'/>
  <text x='300' y='500' text-anchor='middle' font-size='34' font-family='Arial,sans-serif' font-weight='700' fill='#173033'>{safe_title}</text>
</svg>"""
    return ContentFile(svg.encode('utf-8'), name=filename)


def banner_svg(filename, title, subtitle, accent='#0f766e', accent2='#134e4a'):
    safe_title = (title or '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    safe_sub = (subtitle or '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    svg = f"""<svg xmlns='http://www.w3.org/2000/svg' width='1600' height='700' viewBox='0 0 1600 700'>
  <defs>
    <linearGradient id='bg' x1='0' y1='0' x2='1' y2='1'>
      <stop offset='0%' stop-color='{accent2}'/>
      <stop offset='100%' stop-color='{accent}'/>
    </linearGradient>
  </defs>
  <rect width='1600' height='700' fill='url(#bg)'/>
  <circle cx='1320' cy='180' r='220' fill='#ffffff' fill-opacity='0.06'/>
  <circle cx='1180' cy='560' r='260' fill='#ffffff' fill-opacity='0.05'/>
  <g transform='translate(980 120)'>
    <rect x='70' y='0' rx='10' width='52' height='40' fill='#d8ebe7'/>
    <path d='M30 52 C18 90 10 140 10 210 C10 320 48 390 98 390 C148 390 186 320 186 210 C186 140 178 90 166 52 Z' fill='rgba(255,255,255,0.92)'/>
    <rect x='58' y='210' rx='10' width='80' height='54' fill='{accent}'/>
    <text x='98' y='244' text-anchor='middle' font-size='14' font-family='Arial,sans-serif' font-weight='700' fill='#ffffff'>TOMCHI</text>
  </g>
  <g transform='translate(1210 170) scale(0.82)'>
    <rect x='70' y='0' rx='10' width='52' height='40' fill='#d8ebe7'/>
    <path d='M30 52 C18 90 10 140 10 210 C10 320 48 390 98 390 C148 390 186 320 186 210 C186 140 178 90 166 52 Z' fill='rgba(255,255,255,0.75)'/>
  </g>
  <text x='100' y='170' font-size='72' font-family='Arial,sans-serif' font-weight='700' fill='#ffffff'>{safe_title}</text>
  <text x='100' y='250' font-size='34' font-family='Arial,sans-serif' fill='#dff3ef'>{safe_sub}</text>
  <rect x='100' y='320' rx='34' width='240' height='68' fill='#ffffff'/>
  <text x='220' y='364' text-anchor='middle' font-size='24' font-family='Arial,sans-serif' font-weight='700' fill='{accent2}'>Tomchi.uz</text>
  <text x='100' y='610' font-size='24' font-family='Arial,sans-serif' fill='#d7ece8'>Original mahsulot · Tez yetkazib berish · O'zbekiston bo'ylab</text>
</svg>"""
    return ContentFile(svg.encode('utf-8'), name=filename)


def upsert_category(data):
    obj, _ = Category.objects.update_or_create(
        name=data['name'],
        defaults={
            'name_ru': data['name_ru'],
            'name_en': data['name_en'],
            'is_active': data.get('is_active', True),
        },
    )
    obj.logo.save(data['logo_name'], category_svg(data['logo_name'], data['name'], data['accent']), save=True)
    return obj


def upsert_product(category, data):
    obj, _ = Product.objects.update_or_create(
        name=data['name'],
        defaults={
            'category': category,
            'name_ru': data['name_ru'],
            'name_en': data['name_en'],
            'description': data['description'],
            'description_ru': data['description_ru'],
            'description_en': data['description_en'],
            'price': Decimal(data['price']),
            'discount_price': Decimal(data['discount_price']) if data.get('discount_price') else None,
            'discount_status': bool(data.get('discount_price')),
            'count': int(data['stock']),
        },
    )
    obj.image.save(
        data['image_name'],
        svg_file(
            data['image_name'],
            data['name'],
            data.get('subtitle', ''),
            accent=data.get('accent', '#0f766e'),
            bg=data.get('bg', '#f3fbf9'),
            icon=data.get('icon', 'bottle'),
        ),
        save=True,
    )
    return obj


CATALOG = [
    {
        'name': 'Pena shampunlar',
        'name_ru': 'Пенные шампуни',
        'name_en': 'Foam shampoos',
        'is_active': True,
        'logo_name': 'cat-pena.svg',
        'accent': '#0f766e',
        'products': [
            dict(name='Tomchi Pena Fresh 500ml', name_ru='Tomchi Пена Fresh 500мл', name_en='Tomchi Foam Fresh 500ml', description="Yuz va tana uchun yumshoq pena. Terini quritmaydi, kundalik foydalanishga mos.", description_ru='Мягкая пена для лица и тела. Не сушит кожу, подходит для ежедневного использования.', description_en='Gentle foam for face and body. Does not dry skin, suitable for daily use.', price='39000', discount_price='34000', stock=48, image_name='pena-fresh-500.svg', subtitle='500 ml · kundalik', accent='#0f766e', bg='#eefaf7', icon='foam'),
            dict(name='Tomchi Pena Sensitive 500ml', name_ru='Tomchi Пена Sensitive 500мл', name_en='Tomchi Foam Sensitive 500ml', description="Sezgir teri uchun xushbo'ysiz formula. Yumshoq tozalaydi va tinchlantiradi.", description_ru='Формула без отдушки для чувствительной кожи. Мягко очищает и успокаивает.', description_en='Fragrance-free formula for sensitive skin. Gently cleanses and soothes.', price='42000', discount_price='37000', stock=36, image_name='pena-sensitive-500.svg', subtitle='500 ml · sensitive', accent='#2a8c82', bg='#f2fbfa', icon='foam'),
            dict(name='Tomchi Pena Cool 400ml', name_ru='Tomchi Пена Cool 400мл', name_en='Tomchi Foam Cool 400ml', description='Yengil mentol effekti bilan tetiklantiruvchi pena. Yozgi kundalik parvarish uchun.', description_ru='Освежающая пена с лёгким эффектом ментола. Для летнего ежедневного ухода.', description_en='Refreshing foam with a light menthol effect. For summer daily care.', price='36000', discount_price='', stock=52, image_name='pena-cool-400.svg', subtitle='400 ml · fresh', accent='#1d8f8a', bg='#eef9f8', icon='foam'),
            dict(name='Tomchi Pena Baby 300ml', name_ru='Tomchi Пена Baby 300мл', name_en='Tomchi Foam Baby 300ml', description="Bolalar terisi uchun juda yumshoq pena. Ko'zni achishtirmaydigan formula.", description_ru='Очень мягкая пена для детской кожи. Формула, не раздражающая глаза.', description_en='Very gentle foam for kids skin. Tear-free formula.', price='33000', discount_price='29000', stock=40, image_name='pena-baby-300.svg', subtitle='300 ml · baby care', accent='#3aa6a0', bg='#f3fbfa', icon='kids'),
            dict(name='Tomchi Pena Luxury 750ml', name_ru='Tomchi Пена Luxury 750мл', name_en='Tomchi Foam Luxury 750ml', description="Katta hajmli premium pena. Oilaviy foydalanish uchun tejamkor va qulay.", description_ru='Премиальная пена большого объёма. Экономично и удобно для всей семьи.', description_en='Large premium foam. Economical and convenient for family use.', price='59000', discount_price='52000', stock=24, image_name='pena-luxury-750.svg', subtitle='750 ml · family size', accent='#136f69', bg='#edf8f6', icon='foam'),
            dict(name='Tomchi Pena Aloe 500ml', name_ru='Tomchi Пена Aloe 500мл', name_en='Tomchi Foam Aloe 500ml', description="Aloe ekstrakti bilan namlovchi pena. Terini yumshoq va toza his qildiradi.", description_ru='Увлажняющая пена с экстрактом алоэ. Делает кожу мягкой и чистой.', description_en='Moisturizing foam with aloe extract. Leaves skin soft and clean.', price='41000', discount_price='', stock=33, image_name='pena-aloe-500.svg', subtitle='500 ml · aloe vera', accent='#4cae7a', bg='#f2fbf5', icon='foam'),
        ],
    },
    {
        'name': 'Shampunlar',
        'name_ru': 'Шампуни',
        'name_en': 'Shampoos',
        'is_active': True,
        'logo_name': 'cat-shampoo.svg',
        'accent': '#1f6f78',
        'products': [
            dict(name='Tomchi Shampoo Classic 400ml', name_ru='Tomchi Шампунь Classic 400мл', name_en='Tomchi Shampoo Classic 400ml', description="Kundalik foydalanish uchun klassik shampun. Sochni toza va yengil qiladi.", description_ru='Классический шампунь для ежедневного использования. Делает волосы чистыми и лёгкими.', description_en='Classic shampoo for daily use. Makes hair clean and light.', price='35000', discount_price='31000', stock=60, image_name='shampoo-classic-400.svg', subtitle='400 ml · classic', accent='#1f6f78', bg='#f0f8fa', icon='bottle'),
            dict(name='Tomchi Shampoo Anti-Dandruff 400ml', name_ru='Tomchi Шампунь Anti-Dandruff 400мл', name_en='Tomchi Shampoo Anti-Dandruff 400ml', description="Qazg'oqqa qarshi faol formula. Bosh terisini tozalaydi va yangilaydi.", description_ru='Активная формула против перхоти. Очищает и освежает кожу головы.', description_en='Active anti-dandruff formula. Cleanses and refreshes scalp.', price='43000', discount_price='39000', stock=42, image_name='shampoo-antidandruff-400.svg', subtitle='400 ml · anti-dandruff', accent='#2b7a78', bg='#f1f9f8', icon='bottle'),
            dict(name='Tomchi Shampoo Argan 500ml', name_ru='Tomchi Шампунь Argan 500мл', name_en='Tomchi Shampoo Argan 500ml', description="Argan moyi bilan oziqlantiruvchi shampun. Sochga jilo va yumshoqlik beradi.", description_ru='Питательный шампунь с аргановым маслом. Придаёт волосам блеск и мягкость.', description_en='Nourishing shampoo with argan oil. Adds shine and softness to hair.', price='49000', discount_price='', stock=28, image_name='shampoo-argan-500.svg', subtitle='500 ml · argan oil', accent='#8a6a3d', bg='#fbf7f2', icon='bottle'),
            dict(name='Tomchi Shampoo Men 400ml', name_ru='Tomchi Шампунь Men 400мл', name_en='Tomchi Shampoo Men 400ml', description="Erkaklar uchun kuchli tozalovchi shampun. Tetiklantiruvchi ifor va toza his.", description_ru='Сильный очищающий шампунь для мужчин. Бодрящий аромат и ощущение чистоты.', description_en='Strong cleansing shampoo for men. Invigorating scent and clean feel.', price='37000', discount_price='33000', stock=55, image_name='shampoo-men-400.svg', subtitle='400 ml · for men', accent='#244b5e', bg='#f2f6f8', icon='bottle'),
            dict(name='Tomchi Shampoo Volume 500ml', name_ru='Tomchi Шампунь Volume 500мл', name_en='Tomchi Shampoo Volume 500ml', description="Sochga hajm beruvchi yengil formula. Yupqa sochlar uchun mos.", description_ru='Лёгкая формула для объёма волос. Подходит для тонких волос.', description_en='Lightweight volume formula. Suitable for thin hair.', price='45000', discount_price='', stock=31, image_name='shampoo-volume-500.svg', subtitle='500 ml · volume', accent='#3c7d8a', bg='#f1f8fa', icon='bottle'),
            dict(name='Tomchi Shampoo Keratin 500ml', name_ru='Tomchi Шампунь Keratin 500мл', name_en='Tomchi Shampoo Keratin 500ml', description="Keratinli tiklovchi shampun. Sochni silliq va mustahkam ko'rinishga olib keladi.", description_ru='Восстанавливающий шампунь с кератином. Делает волосы гладкими и крепкими.', description_en='Restoring shampoo with keratin. Makes hair smooth and strong.', price='52000', discount_price='46000', stock=22, image_name='shampoo-keratin-500.svg', subtitle='500 ml · keratin', accent='#546c78', bg='#f4f7f8', icon='bottle'),
        ],
    },
    {
        'name': 'Losonlar va krem',
        'name_ru': 'Лосьоны и кремы',
        'name_en': 'Lotions and creams',
        'is_active': True,
        'logo_name': 'cat-lotion.svg',
        'accent': '#6b8f71',
        'products': [
            dict(name='Tomchi Body Lotion Aloe 300ml', name_ru='Tomchi Лосьон Aloe 300мл', name_en='Tomchi Body Lotion Aloe 300ml', description="Aloe bilan namlovchi loson. Terini yumshoq va silliq qiladi.", description_ru='Увлажняющий лосьон с алоэ. Делает кожу мягкой и гладкой.', description_en='Moisturizing lotion with aloe. Makes skin soft and smooth.', price='32000', discount_price='28000', stock=44, image_name='lotion-aloe-300.svg', subtitle='300 ml · moisturizing', accent='#6b8f71', bg='#f5faf6', icon='bottle'),
            dict(name='Tomchi Hand Cream 100ml', name_ru='Tomchi Крем для рук 100мл', name_en='Tomchi Hand Cream 100ml', description="Qo'l terisi uchun tez singuvchi krem. Quruqlikdan himoya qiladi.", description_ru='Быстро впитывающийся крем для рук. Защищает от сухости.', description_en='Fast-absorbing hand cream. Protects from dryness.', price='24000', discount_price='', stock=70, image_name='hand-cream-100.svg', subtitle='100 ml · hand care', accent='#8a9e7b', bg='#f8faf6', icon='jar'),
            dict(name='Tomchi Body Lotion Shea 300ml', name_ru='Tomchi Лосьон Shea 300мл', name_en='Tomchi Body Lotion Shea 300ml', description="Shea moyi bilan chuqur oziqlantirish. Quruq teri uchun ideal.", description_ru='Глубокое питание с маслом ши. Идеально для сухой кожи.', description_en='Deep nourishment with shea butter. Ideal for dry skin.', price='36000', discount_price='32000', stock=29, image_name='lotion-shea-300.svg', subtitle='300 ml · shea butter', accent='#9b8b6b', bg='#fbf8f2', icon='bottle'),
            dict(name='Tomchi Face Cream Soft 75ml', name_ru='Tomchi Крем для лица Soft 75мл', name_en='Tomchi Face Cream Soft 75ml', description="Yuz uchun yengil kundalik krem. Namlikni uzoq saqlaydi.", description_ru='Лёгкий ежедневный крем для лица. Долго сохраняет влагу.', description_en='Light daily face cream. Keeps moisture for a long time.', price='28000', discount_price='', stock=38, image_name='face-cream-75.svg', subtitle='75 ml · face care', accent='#7e9b8f', bg='#f5f9f8', icon='jar'),
        ],
    },
    {
        'name': 'Soqol olish',
        'name_ru': 'Для бритья',
        'name_en': 'Shaving',
        'is_active': True,
        'logo_name': 'cat-shave.svg',
        'accent': '#374b5a',
        'products': [
            dict(name='Tomchi Shaving Foam Classic 200ml', name_ru='Tomchi Пена для бритья Classic 200мл', name_en='Tomchi Shaving Foam Classic 200ml', description="Boy ko'pik hosil qiluvchi soqol olish penasi. Silliq sirpanish va qulaylik.", description_ru='Пена для бритья с богатой пеной. Гладкое скольжение и комфорт.', description_en='Rich shaving foam. Smooth glide and comfort.', price='30000', discount_price='27000', stock=47, image_name='shave-classic-200.svg', subtitle='200 ml · classic', accent='#374b5a', bg='#f4f6f8', icon='can'),
            dict(name='Tomchi Shaving Foam Fresh 200ml', name_ru='Tomchi Пена для бритья Fresh 200мл', name_en='Tomchi Shaving Foam Fresh 200ml', description="Fresh iforli soqol olish penasi. Tetiklantiruvchi va yumshoq ta'sir.", description_ru='Пена для бритья со свежим ароматом. Освежающий и мягкий эффект.', description_en='Shaving foam with fresh scent. Refreshing and gentle effect.', price='32000', discount_price='', stock=35, image_name='shave-fresh-200.svg', subtitle='200 ml · fresh', accent='#2f6f7a', bg='#f2f8f9', icon='can'),
            dict(name='Tomchi After Shave Balm 150ml', name_ru='Tomchi Бальзам после бритья 150мл', name_en='Tomchi After Shave Balm 150ml', description="Soqoldan keyin tinchlantiruvchi balzam. Tirnashishni kamaytiradi.", description_ru='Успокаивающий бальзам после бритья. Уменьшает раздражение.', description_en='Soothing after shave balm. Reduces irritation.', price='34000', discount_price='30000', stock=26, image_name='aftershave-balm-150.svg', subtitle='150 ml · soothing', accent='#4a6572', bg='#f4f7f8', icon='bottle'),
        ],
    },
    {
        'name': 'Gigiena vositalari',
        'name_ru': 'Средства гигиены',
        'name_en': 'Hygiene products',
        'is_active': True,
        'logo_name': 'cat-hygiene.svg',
        'accent': '#2f8f8b',
        'products': [
            dict(name='Tomchi Liquid Soap 500ml', name_ru='Tomchi Жидкое мыло 500мл', name_en='Tomchi Liquid Soap 500ml', description="Kundalik foydalanish uchun suyuq sovun. Qo'lni yumshoq tozalaydi.", description_ru='Жидкое мыло для ежедневного использования. Мягко очищает руки.', description_en='Liquid soap for daily use. Gently cleans hands.', price='25000', discount_price='22000', stock=80, image_name='liquid-soap-500.svg', subtitle='500 ml · hand wash', accent='#2f8f8b', bg='#f1faf9', icon='bottle'),
            dict(name='Tomchi Liquid Soap Antibacterial 500ml', name_ru='Tomchi Антибактериальное мыло 500мл', name_en='Tomchi Antibacterial Liquid Soap 500ml', description="Antibakterial formula bilan suyuq sovun. Kundalik himoya uchun.", description_ru='Жидкое мыло с антибактериальной формулой. Для ежедневной защиты.', description_en='Liquid soap with antibacterial formula. For daily protection.', price='28000', discount_price='', stock=64, image_name='liquid-soap-antibacterial-500.svg', subtitle='500 ml · antibacterial', accent='#3a8d97', bg='#f1f9fa', icon='bottle'),
            dict(name='Tomchi Shower Gel Ocean 400ml', name_ru='Tomchi Гель для душа Ocean 400мл', name_en='Tomchi Shower Gel Ocean 400ml', description="Ocean iforli tetiklantiruvchi dush geli. Terini toza va yangilangan his qiladi.", description_ru='Освежающий гель для душа с ароматом океана. Ощущение чистоты и свежести.', description_en='Refreshing ocean shower gel. Leaves skin clean and fresh.', price='33000', discount_price='29000', stock=39, image_name='shower-ocean-400.svg', subtitle='400 ml · ocean fresh', accent='#2f8796', bg='#f1f8fa', icon='bottle'),
            dict(name='Tomchi Shower Gel Citrus 400ml', name_ru='Tomchi Гель для душа Citrus 400мл', name_en='Tomchi Shower Gel Citrus 400ml', description="Sitrus iforli energiya beruvchi dush geli. Ertalabki tetiklik uchun.", description_ru='Бодрящий гель для душа с цитрусовым ароматом. Для утренней свежести.', description_en='Energizing citrus shower gel. For morning freshness.', price='33000', discount_price='', stock=41, image_name='shower-citrus-400.svg', subtitle='400 ml · citrus', accent='#d39b2a', bg='#fffaf0', icon='bottle'),
            dict(name='Tomchi Intimate Gel 250ml', name_ru='Tomchi Интим-гель 250мл', name_en='Tomchi Intimate Gel 250ml', description="Nozik gigiena uchun yumshoq gel. pH muvozanatiga ehtiyotkor.", description_ru='Мягкий гель для интимной гигиены. Бережно к pH-балансу.', description_en='Gentle intimate hygiene gel. Careful with pH balance.', price='29000', discount_price='', stock=27, image_name='intimate-gel-250.svg', subtitle='250 ml · gentle care', accent='#8a7bb0', bg='#f8f6fb', icon='bottle'),
        ],
    },
    {
        'name': 'Bolalar uchun',
        'name_ru': 'Для детей',
        'name_en': 'For kids',
        'is_active': True,
        'logo_name': 'cat-kids.svg',
        'accent': '#f0a33a',
        'products': [
            dict(name='Tomchi Kids Shampoo Banana 300ml', name_ru='Tomchi Детский шампунь Banana 300мл', name_en='Tomchi Kids Shampoo Banana 300ml', description="Bolalar uchun yumshoq shampun. Banan ifori, ko'zni achishtirmaydi.", description_ru='Мягкий шампунь для детей. Аромат банана, не щиплет глаза.', description_en='Gentle kids shampoo. Banana scent, tear-free.', price='29000', discount_price='26000', stock=50, image_name='kids-banana-300.svg', subtitle='300 ml · banana', accent='#f0a33a', bg='#fff9ee', icon='kids'),
            dict(name='Tomchi Kids Foam Strawberry 300ml', name_ru='Tomchi Детская пена Strawberry 300мл', name_en='Tomchi Kids Foam Strawberry 300ml', description="Qulupnay iforli bolalar penasi. Yumshoq va xavfsiz tozalash.", description_ru='Детская пена с ароматом клубники. Мягкое и безопасное очищение.', description_en='Strawberry kids foam. Soft and safe cleansing.', price='30000', discount_price='', stock=34, image_name='kids-strawberry-300.svg', subtitle='300 ml · strawberry', accent='#e07a8b', bg='#fff5f7', icon='kids'),
            dict(name='Tomchi Kids Bath 2in1 350ml', name_ru='Tomchi Детский гель 2в1 350мл', name_en='Tomchi Kids Bath 2in1 350ml', description="Soch va tana uchun 2 tasi 1 da bolalar vositasi. Tez va qulay.", description_ru='Средство 2 в 1 для волос и тела. Быстро и удобно.', description_en='2-in-1 for hair and body. Fast and convenient.', price='34000', discount_price='30000', stock=32, image_name='kids-2in1-350.svg', subtitle='350 ml · 2 in 1', accent='#5cb3d6', bg='#f2f9fc', icon='kids'),
        ],
    },
    {
        'name': "To'plamlar",
        'name_ru': 'Наборы',
        'name_en': 'Gift sets',
        'is_active': True,
        'logo_name': 'cat-sets.svg',
        'accent': '#7a5c8a',
        'products': [
            dict(name='Tomchi Family Set', name_ru='Tomchi Семейный набор', name_en='Tomchi Family Set', description="Oilaviy to'plam: pena shampun, suyuq sovun va dush geli. Kundalik foydalanish uchun qulay tanlov.", description_ru='Семейный набор: пенка, жидкое мыло и гель для душа. Удобный выбор для everyday.', description_en='Family set: foam shampoo, liquid soap and shower gel. Convenient everyday choice.', price='99000', discount_price='89000', stock=18, image_name='set-family.svg', subtitle='3 mahsulot · family', accent='#7a5c8a', bg='#f8f5fa', icon='set'),
            dict(name='Tomchi Men Care Set', name_ru='Tomchi Мужской набор', name_en='Tomchi Men Care Set', description="Erkaklar uchun to'plam: soqol olish penasi, shampun va after shave balzam.", description_ru='Мужской набор: пена для бритья, шампунь и бальзам после бритья.', description_en='Men care set: shaving foam, shampoo and after shave balm.', price='95000', discount_price='84000', stock=15, image_name='set-men.svg', subtitle='3 mahsulot · men care', accent='#4b6272', bg='#f4f7f8', icon='set'),
            dict(name='Tomchi Baby Care Set', name_ru='Tomchi Детский набор', name_en='Tomchi Baby Care Set', description="Bolalar uchun yumshoq parvarish to'plami. Sovg'a uchun ham mos.", description_ru='Набор мягкого ухода для детей. Подходит и как подарок.', description_en='Gentle baby care set. Also great as a gift.', price='88000', discount_price='79000', stock=20, image_name='set-baby.svg', subtitle='3 mahsulot · baby', accent='#e0a04a', bg='#fff9f1', icon='set'),
        ],
    },
]


BANNERS = [
    {
        'title': "Tomchi pena shampun — toza va yumshoq parvarish",
        'description': "Kundalik foydalanish uchun eng mashhur pena shampunlar. Yumshoq formula, yoqimli ifor.",
        'product_name': 'Tomchi Pena Fresh 500ml',
        'image_name': 'banner-pena.svg',
        'accent': '#1a9a8f',
        'accent2': '#0f5f63',
    },
    {
        'title': "Oilaviy to'plamlar — qulay va tejamkor",
        'description': "Tayyor to'plamlarni tanlang: oila, erkaklar yoki bolalar parvarishi uchun.",
        'product_name': 'Tomchi Family Set',
        'image_name': 'banner-family.svg',
        'accent': '#7a5c8a',
        'accent2': '#4a3458',
    },
    {
        'title': "Yangi mavsum — yangi gigiena odatlari",
        'description': "Suyuq sovun, dush geli va losonlar: kundalik gigiena uchun hammasi bir joyda.",
        'product_name': 'Tomchi Liquid Soap 500ml',
        'image_name': 'banner-hygiene.svg',
        'accent': '#2f8796',
        'accent2': '#1f5660',
    },
]


def populate():
    ensure_media_dirs()
    created_products = 0
    updated_products = 0

    with transaction.atomic():
        category_map = {}
        for cat_data in CATALOG:
            cat = upsert_category(cat_data)
            category_map[cat.name] = cat
            for pdata in cat_data['products']:
                existed = Product.objects.filter(name=pdata['name']).exists()
                upsert_product(cat, pdata)
                if existed:
                    updated_products += 1
                else:
                    created_products += 1

        # Bannerlar
        for b in BANNERS:
            product = Product.objects.filter(name=b['product_name']).first()
            banner, _ = Banner.objects.update_or_create(
                title=b['title'],
                defaults={
                    'description': b['description'],
                    'product_1': product,
                },
            )
            banner.image.save(
                b['image_name'],
                banner_svg(b['image_name'], b['title'], b['description'], b['accent'], b['accent2']),
                save=True,
            )

    total = Product.objects.count()
    active_cats = Category.objects.filter(is_active=True).count()
    banners = Banner.objects.count()
    print(f" Tayyor. Mahsulotlar: {total} (yangi: {created_products}, yangilangan: {updated_products})")
    print(f" Kategoriyalar: {active_cats} ta faol, Bannerlar: {banners} ta")
    print(" Admin: python manage.py createsuperuser")


if __name__ == '__main__':
    populate()
