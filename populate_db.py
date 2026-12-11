import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from main.models import Category, Product, Banner, EnterProduct
from django.core.files.base import ContentFile

def svg_file(filename, label, color='#0f766e', width=800, height=800):
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
        f'<rect width="{width}" height="{height}" fill="{color}"/>'
        f'<text x="{width // 2}" y="{height // 2 + 30}" font-family="Arial, sans-serif" font-size="{int(height * 0.12)}" font-weight="700" fill="#ffffff" text-anchor="middle">{label}</text>'
        '</svg>'
    )
    return ContentFile(svg.encode('utf-8'), filename)

def populate_data():
    # Create Categories
    categories_data = [
        {'name': 'Pena shampunlar', 'is_active': True},
        {'name': 'Shampunlar', 'is_active': True},
        {'name': 'Losonlar', 'is_active': True},
        {'name': 'Soqol olish vositalari', 'is_active': True},
        {'name': 'Gigiena vositalari', 'is_active': True},
    ]
    
    categories = []
    for cat_data in categories_data:
        cat, created = Category.objects.get_or_create(
            name=cat_data['name'],
            defaults={'is_active': cat_data['is_active']}
        )
        if created:
            logo = svg_file(
                f"{cat.name.lower().replace(' ', '_')}.svg",
                cat.name,
                '#0f766e',
                400,
                400,
            )
            cat.logo = logo
            cat.save()
            print(f"Created category: {cat.name}")
        categories.append(cat)
    
    # Create Products
    products_data = [
        {
            'name': 'Tomchi Pena Shampun 500ml',
            'category': categories[0],
            'description': 'Yuqori ko‘pikli pena shampun. Terini yumshatadi, toza his qoldiradi va idishakda tez quriydi.',
            'price': 45000,
            'discount_price': 39000,
            'discount_status': True,
            'count': 120,
            'image_label': 'PENA',
            'image_color': '#0f766e',
        },
        {
            'name': 'Tomchi Classic Shampun 400ml',
            'category': categories[1],
            'description': 'Klassik shampun, har kuni foydalanish uchun yumshoq va yuvinadigan formula.',
            'price': 38000,
            'discount_price': None,
            'discount_status': False,
            'count': 200,
            'image_label': 'SHAM',
            'image_color': '#0f2a43',
        },
        {
            'name': 'Tomchi Kids Shampun 300ml',
            'category': categories[1],
            'description': 'Bolalar uchun yumshoq shampun. Ko‘zga kirmaydigan formula va yoqimli hid.',
            'price': 35000,
            'discount_price': 32000,
            'discount_status': True,
            'count': 150,
            'image_label': 'KIDS',
            'image_color': '#7c1319',
        },
        {
            'name': 'Tomchi Aloe Vera Loson 250ml',
            'category': categories[2],
            'description': 'Aloe vera bilan loson. Terini namlaydi va quvvatlaydi.',
            'price': 42000,
            'discount_price': None,
            'discount_status': False,
            'count': 90,
            'image_label': 'LOSON',
            'image_color': '#2e7d32',
        },
        {
            'name': 'Tomchi Mint Soqol Olish 200ml',
            'category': categories[3],
            'description': 'Mint hidli soqol olish vositasi. Terini toza va tetik holda qoldiradi.',
            'price': 30000,
            'discount_price': 27000,
            'discount_status': True,
            'count': 110,
            'image_label': 'MINT',
            'image_color': '#00695c',
        },
        {
            'name': 'Tomchi Antibakterial Yuvish Gel 500ml',
            'category': categories[4],
            'description': 'Antibakterial yuvish geli. Qo‘l va tanani gigiyenik tozalaydi.',
            'price': 28000,
            'discount_price': None,
            'discount_status': False,
            'count': 130,
            'image_label': 'GEL',
            'image_color': '#1565c0',
        },
    ]
    
    products = []
    for prod_data in products_data:
        image_label = prod_data.pop('image_label')
        image_color = prod_data.pop('image_color')
        category = prod_data.pop('category')
        
        product, created = Product.objects.get_or_create(
            name=prod_data['name'],
            category=category,
            defaults=prod_data
        )
        
        if created:
            image = svg_file(
                f"{product.name.lower().replace(' ', '_')}.svg",
                image_label,
                image_color,
            )
            product.image = image
            product.save()
            print(f"Created product: {product.name}")
        products.append(product)
    
    # Create Banners
    banners_data = [
        {
            'title': 'Tomchi pena shampun — yangi partiya',
            'description': 'Yuqori ko‘pikli, o‘z retsepturali pena shampunlar ombatda.',
            'product_1': products[0],
            'image_label': 'PENA',
            'image_color': '#0f766e',
        },
        {
            'title': 'O‘z ishlab chiqarish',
            'description': 'Shampun, loson va gigiena vositalari — Tomchi retsepturasi bilan.',
            'product_1': products[1],
            'image_label': 'TOMCHI',
            'image_color': '#0f2a43',
        },
    ]
    
    for banner_data in banners_data:
        image_label = banner_data.pop('image_label')
        image_color = banner_data.pop('image_color')
        product_1 = banner_data.pop('product_1')
        
        banner, created = Banner.objects.get_or_create(
            title=banner_data['title'],
            defaults={**banner_data, 'product_1': product_1}
        )
        
        if created:
            image = svg_file(
                f"banner_{banner.title.lower().replace(' ', '_')}.svg",
                image_label,
                image_color,
                1200,
                400,
            )
            banner.image = image
            banner.save()
            print(f"Created banner: {banner.title}")
    
    # Create EnterProduct (inventory entries)
    for product in products:
        enter_product, created = EnterProduct.objects.get_or_create(
            product=product,
            defaults={'count': product.count}
        )
        if created:
            print(f"Created inventory entry for: {product.name}")
    
    print("\nDatabase populated successfully!")

if __name__ == '__main__':
    populate_data()
