import os
import random
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings_sqlite')
os.environ.setdefault('AUTO_TRANSLATE', '0')
django.setup()

from main.models import Category, Product, EnterProduct
from django.core.files.base import ContentFile

random.seed(42)

COLORS = ['#0f766e', '#0f2a43', '#7c1319', '#2e7d32', '#00695c', '#1565c0', '#6a1b9a', '#e65100']

CATEGORY_DATA = {
    'Pena shampunlar': {
        'names': [
            'Tomchi Pena Shampun {v}ml', 'Tomchi Premium Pena {v}ml', 'Tomchi Soft Pena {v}ml',
            'Tomchi Fresh Pena {v}ml', 'Tomchi Deep Clean Pena {v}ml', 'Tomchi Volume Pena {v}ml',
            'Tomchi Repair Pena {v}ml', 'Tomchi Color Safe Pena {v}ml', 'Tomchi Anti-Dandruff Pena {v}ml',
            'Tomchi Moisture Pena {v}ml', 'Tomchi Gentle Pena {v}ml', 'Tomchi Pro Pena {v}ml',
        ],
        'desc': 'Yuqori ko‘pikli pena shampun. Terini yumshatadi, sochni toza va yaltiroq qoldiradi.',
        'prices': (35000, 65000),
        'volumes': [250, 300, 400, 500, 750, 1000],
    },
    'Shampunlar': {
        'names': [
            'Tomchi Classic Shampun {v}ml', 'Tomchi Daily Shampun {v}ml', 'Tomchi Herbal Shampun {v}ml',
            'Tomchi Coconut Shampun {v}ml', 'Tomchi Argan Shampun {v}ml', 'Tomchi Tea Tree Shampun {v}ml',
            'Tomchi Kids Shampun {v}ml', 'Tomchi Men Shampun {v}ml', 'Tomchi Dry Hair Shampun {v}ml',
            'Tomchi Oily Hair Shampun {v}ml', 'Tomchi Travel Shampun {v}ml', 'Tomchi Family Shampun {v}ml',
        ],
        'desc': 'Klassik shampun, har kuni foydalanish uchun yumshoq va yuvinadigan formula.',
        'prices': (30000, 60000),
        'volumes': [200, 250, 300, 400, 500, 750],
    },
    'Gel': {
        'names': [
            'Tomchi Antibakterial Gel {v}ml', 'Tomchi Hand Gel {v}ml', 'Tomchi Body Wash Gel {v}ml',
            'Tomchi Aloe Gel {v}ml', 'Tomchi Mint Gel {v}ml', 'Tomchi Lemon Gel {v}ml',
            'Tomchi Sensitive Gel {v}ml', 'Tomchi Travel Gel {v}ml', 'Tomchi Family Gel {v}ml',
            'Tomchi Deep Clean Gel {v}ml', 'Tomchi Moisturizing Gel {v}ml', 'Tomchi Refresh Gel {v}ml',
        ],
        'desc': 'Gigiyenik gel. Qo‘l va tanani toza, nam va tetik holda qoldiradi.',
        'prices': (25000, 55000),
        'volumes': [200, 250, 300, 400, 500, 750],
    },
    'parashok': {
        'names': [
            'Tomchi Kir Yuvish Parashoki {v}g', 'Tomchi Color Parashok {v}g', 'Tomchi Baby Parashok {v}g',
            'Tomchi Sensitive Parashok {v}g', 'Tomchi Deep Clean Parashok {v}g', 'Tomchi Fresh Parashok {v}g',
            'Tomchi Whitening Parashok {v}g', 'Tomchi Concentrate Parashok {v}g', 'Tomchi Eco Parashok {v}g',
            'Tomchi Quick Wash Parashok {v}g', 'Tomchi Heavy Duty Parashok {v}g', 'Tomchi Travel Parashok {v}g',
        ],
        'desc': 'Kir yuvish parashoki. Dog‘larni samarali tozalaydi va kiyimlarni yangi ko‘rinishda saqlaydi.',
        'prices': (40000, 90000),
        'volumes': [500, 1000, 1500, 2000, 3000, 4500],
    },
}


def svg_file(filename, label, color='#0f766e', width=800, height=800):
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
        f'<rect width="{width}" height="{height}" fill="{color}"/>'
        f'<text x="{width // 2}" y="{height // 2 + 30}" font-family="Arial, sans-serif" font-size="{int(height * 0.12)}" font-weight="700" fill="#ffffff" text-anchor="middle">{label}</text>'
        '</svg>'
    )
    return ContentFile(svg.encode('utf-8'), filename)


def generate_products():
    total_created = 0
    for category in Category.objects.all():
        data = CATEGORY_DATA.get(category.name)
        if not data:
            print(f"Kategorya uchun ma'lumot yo'q: {category.name}")
            continue

        names = data['names']
        existing_names = set(
            Product.objects.filter(category=category).values_list('name', flat=True)
        )
        needed = max(0, 50 - len(existing_names))
        created_in_cat = 0
        i = 0
        while created_in_cat < needed:
            template = names[i % len(names)]
            volume = data['volumes'][i % len(data['volumes'])]
            name = template.format(v=volume)
            if name in existing_names:
                name = f"{name} #{i}"
            j = 1
            while name in existing_names:
                name = f"{template.format(v=volume)} #{i}-{j}"
                j += 1
            existing_names.add(name)

            price = random.randint(*data['prices'])
            has_discount = random.random() < 0.35
            discount_price = int(price * random.uniform(0.75, 0.9)) if has_discount else None
            count = random.randint(20, 300)
            color = COLORS[i % len(COLORS)]

            product, created = Product.objects.get_or_create(
                name=name,
                category=category,
                defaults={
                    'description': data['desc'],
                    'price': price,
                    'discount_price': discount_price,
                    'discount_status': has_discount,
                    'count': count,
                }
            )

            if created:
                product.image = svg_file(
                    f"{product.name.lower().replace(' ', '_').replace('#', '')}.svg",
                    category.name.split()[0][:6].upper(),
                    color,
                )
                product.save()
                EnterProduct.objects.get_or_create(
                    product=product,
                    defaults={'count': count}
                )
                created_in_cat += 1
                total_created += 1
            i += 1

        print(f"{category.name}: {created_in_cat} ta yangi mahsulot (jami {len(existing_names)})")

    print(f"\nJami: {total_created} ta mahsulot qo'shildi. Barcha mahsulotlar: {Product.objects.count()}")


if __name__ == '__main__':
    generate_products()
