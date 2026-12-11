from unittest.mock import patch

from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.test import Client, TestCase, override_settings
from django.utils.translation import override
from rest_framework.test import APIClient

from .models import Cart, Category, Product, User
from .services import get_or_create_active_cart
from .translation import translate_product


@override_settings(AUTO_TRANSLATE=False)
class ApiSmokeTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.category = Category.objects.create(name='Test kategoriya', is_active=True)
        self.product = Product.objects.create(
            category=self.category,
            name='Test mahsulot',
            description='API test mahsuloti',
            price='100000.00',
            count=10,
        )

    def test_public_catalog(self):
        response = self.client.get('/api/products/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 1)

        response = self.client.get(f'/api/products/{self.product.code}/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['name'], self.product.name)

        response = self.client.get('/api/categories/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 1)

    def test_product_sections(self):
        Category.objects.create(name="Bo'sh kategoriya", is_active=True)

        response = self.client.get('/api/product-sections/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 1)

        section = response.data['results'][0]
        self.assertEqual(section['category']['id'], self.category.id)
        self.assertEqual(len(section['products']), 1)
        self.assertEqual(section['products'][0]['code'], str(self.product.code))

    def test_register_cart_and_checkout(self):
        response = self.client.post(
            '/api/auth/register/',
            {
                'username': 'api_test_user',
                'password': 'secret123',
                'confirm_password': 'secret123',
                'phone': '998901112233',
            },
            format='json',
        )
        self.assertEqual(response.status_code, 201)
        self.assertIn('token', response.data)
        token = response.data['token']

        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token}')

        response = self.client.post(
            '/api/cart/items/',
            {'product_code': str(self.product.code), 'count': 2},
            format='json',
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['total_quantity'], 2)

        item_code = response.data['items'][0]['code']
        response = self.client.patch(
            f'/api/cart/items/{item_code}/', {'count': 3}, format='json'
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['total_quantity'], 3)

        with patch('main.services.queue_order_notification') as send_mock:
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(
                    '/api/orders/checkout/',
                    {
                        'phone': '998901112233',
                        'address': 'Toshkent, test manzil',
                        'latitude': 41.311081,
                        'longitude': 69.240562,
                    },
                    format='json',
                )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['status'], 2)
        send_mock.assert_called_once()

        self.product.refresh_from_db()
        self.assertEqual(self.product.count, 7)
        self.assertEqual(Cart.objects.filter(user__username='api_test_user', status=2).count(), 1)

        response = self.client.get('/api/orders/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 1)


def fake_translation(text, target_language):
    return f'[{target_language}] {text}'


class AutoTranslationTests(TestCase):
    def test_category_is_translated_on_create(self):
        with patch(
            'main.translation.translate_text', side_effect=fake_translation
        ):
            category = Category.objects.create(name='Unitazlar', is_active=True)

        category.refresh_from_db()
        self.assertEqual(category.name_ru, '[ru] Unitazlar')
        self.assertEqual(category.name_en, '[en] Unitazlar')
        with override('ru'):
            self.assertEqual(category.display_name, '[ru] Unitazlar')
        with override('en'):
            self.assertEqual(category.display_name, '[en] Unitazlar')
        with override('uz'):
            self.assertEqual(category.display_name, 'Unitazlar')

    def test_product_is_translated_on_create(self):
        with patch(
            'main.translation.translate_text', side_effect=fake_translation
        ):
            category = Category.objects.create(name='Unitazlar')
            product = Product.objects.create(
                category=category,
                name='Keramik unitaz',
                description='Qulay va gigienik.',
                price='100000.00',
                count=3,
            )

        product.refresh_from_db()
        self.assertEqual(product.name_ru, '[ru] Keramik unitaz')
        self.assertEqual(product.name_en, '[en] Keramik unitaz')
        self.assertEqual(product.description_ru, '[ru] Qulay va gigienik.')
        self.assertEqual(product.description_en, '[en] Qulay va gigienik.')
        with override('ru'):
            self.assertEqual(product.display_name, '[ru] Keramik unitaz')
            self.assertEqual(
                product.display_description, '[ru] Qulay va gigienik.'
            )

    def test_existing_translation_is_not_overwritten(self):
        with patch(
            'main.translation.translate_text', side_effect=fake_translation
        ):
            category = Category.objects.create(name='Unitazlar')
            product = Product.objects.create(
                category=category,
                name='Keramik unitaz',
                name_ru='Qo‘lda yozilgan',
                description='Qulay va gigienik.',
                price='100000.00',
                count=3,
            )

        product.refresh_from_db()
        self.assertEqual(product.name_ru, 'Qo‘lda yozilgan')
        self.assertEqual(product.name_en, '[en] Keramik unitaz')

        with patch('main.translation.translate_text', return_value='Yangi tarjima'):
            translate_product(product, force=True)

        product.refresh_from_db()
        self.assertEqual(product.name_ru, 'Yangi tarjima')
        self.assertEqual(product.name_en, 'Yangi tarjima')
        self.assertEqual(product.description_ru, 'Yangi tarjima')
        self.assertEqual(product.description_en, 'Yangi tarjima')

    def test_failed_translation_falls_back_to_source(self):
        with patch('main.translation.translate_text', return_value=None):
            category = Category.objects.create(name='Unitazlar')
            product = Product.objects.create(
                category=category,
                name='Keramik unitaz',
                description='Qulay va gigienik.',
                price='100000.00',
                count=3,
            )

        product.refresh_from_db()
        self.assertEqual(product.name_ru, '')
        self.assertEqual(product.name_en, '')
        with override('ru'):
            self.assertEqual(product.display_name, 'Keramik unitaz')
            self.assertEqual(product.display_description, 'Qulay va gigienik.')

    def test_api_exposes_translations(self):
        with patch(
            'main.translation.translate_text', side_effect=fake_translation
        ):
            category = Category.objects.create(name='Unitazlar')
            product = Product.objects.create(
                category=category,
                name='Keramik unitaz',
                description='Qulay va gigienik.',
                price='100000.00',
                count=3,
            )

        client = APIClient()
        response = client.get(
            f'/api/products/{product.code}/', HTTP_ACCEPT_LANGUAGE='ru'
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['name_ru'], '[ru] Keramik unitaz')
        self.assertEqual(response.data['display_name'], '[ru] Keramik unitaz')
        self.assertEqual(response.data['category']['name_ru'], '[ru] Unitazlar')
        self.assertEqual(
            response.data['category']['display_name'], '[ru] Unitazlar'
        )


@override_settings(AUTO_TRANSLATE=False)
class LoadSafetyTests(TestCase):
    """Ko'p so'rov va takroriy yuborishda ma'lumotlar buzilmasligini tekshiradi."""

    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.category = Category.objects.create(name='Kategoriya', is_active=True)
        self.product = Product.objects.create(
            category=self.category,
            name='Mahsulot',
            description='Tavsif',
            price='100000.00',
            count=10,
        )
        self.user = User.objects.create_user(username='load_user', password='secret123')
        self.client.force_authenticate(self.user)

    def _add_to_cart(self, count=2):
        response = self.client.post(
            '/api/cart/items/',
            {'product_code': str(self.product.code), 'count': count},
            format='json',
        )
        self.assertEqual(response.status_code, 201)

    def test_parallel_cart_creation_creates_only_one_active_cart(self):
        first = get_or_create_active_cart(self.user)
        second = get_or_create_active_cart(self.user)
        self.assertEqual(first.pk, second.pk)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Cart.objects.create(user=self.user, status=1)

    def test_double_checkout_is_idempotent(self):
        self._add_to_cart()
        with patch('main.services.queue_order_notification') as notify:
            with self.captureOnCommitCallbacks(execute=True):
                first = self.client.post('/api/orders/checkout/', {}, format='json')
                second = self.client.post('/api/orders/checkout/', {}, format='json')

        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(first.data['code'], second.data['code'])
        notify.assert_called_once()

        self.product.refresh_from_db()
        self.assertEqual(self.product.count, 8)
        self.assertEqual(Cart.objects.filter(user=self.user, status=2).count(), 1)

    def test_double_cancel_restores_stock_only_once(self):
        self._add_to_cart()
        with patch('main.services.queue_order_notification'):
            with self.captureOnCommitCallbacks(execute=True):
                order = self.client.post('/api/orders/checkout/', {}, format='json')
        self.assertEqual(order.status_code, 201)

        with patch('main.services.queue_cancel_notification') as notify:
            with self.captureOnCommitCallbacks(execute=True):
                first = self.client.post(
                    f"/api/orders/{order.data['code']}/cancel/",
                    {'reason': 'Bekor'},
                    format='json',
                )
                second = self.client.post(
                    f"/api/orders/{order.data['code']}/cancel/",
                    {'reason': 'Bekor'},
                    format='json',
                )

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        notify.assert_called_once()

        self.product.refresh_from_db()
        self.assertEqual(self.product.count, 10)

    @override_settings(AUTO_TRANSLATE=True)
    def test_stock_update_does_not_trigger_translation(self):
        with patch('main.translation.translate_text') as translate_mock:
            self.product.count = 7
            self.product.save(update_fields=['count'])
        translate_mock.assert_not_called()

    def test_catalog_cache_updates_after_new_product(self):
        first = self.client.get('/api/product-sections/')
        self.assertEqual(len(first.data['results'][0]['products']), 1)

        Product.objects.create(
            category=self.category,
            name='Yangi mahsulot',
            description='Tavsif',
            price='50000.00',
            count=5,
        )

        second = self.client.get('/api/product-sections/')
        self.assertEqual(len(second.data['results'][0]['products']), 2)

    def test_web_cart_order_and_cancel_flow(self):
        web = Client()
        web.force_login(self.user)

        self.assertEqual(
            web.get(f'/add-to-cart/{self.product.code}/').status_code, 302
        )
        self.assertEqual(web.get('/cart/').status_code, 200)

        cart = Cart.objects.get(user=self.user, status=1)
        with patch('main.services.queue_order_notification'):
            response = web.get(f'/order/{cart.code}/')
        self.assertEqual(response.status_code, 200)

        with patch('main.services.queue_cancel_notification'):
            response = web.post(
                f'/cancel-order/{cart.code}/',
                {'reason': 'Bekor'},
                HTTP_X_REQUESTED_WITH='XMLHttpRequest',
            )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['ok'])

        self.product.refresh_from_db()
        self.assertEqual(self.product.count, 10)
