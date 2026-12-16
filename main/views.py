import re

from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import IntegrityError, transaction
from django.db.models import F, Q
from django.utils.translation import gettext as _

from .models import Banner, Product, Category, WishList, Cart, CartProduct, OrderReview, User
from .selectors import grouped_products
from .services import (
    OrderError,
    add_to_cart as add_to_cart_service,
    add_to_wishlist,
    cancel_order as cancel_order_service,
    get_or_create_active_cart,
    place_order,
)

PRODUCTS_PER_PAGE = 24


def _wishlist_ids_for_user(user):
    if not getattr(user, 'is_authenticated', False):
        return []
    return list(WishList.objects.filter(user=user).values_list('product_id', flat=True))


def index(request):
    categories = Category.objects.all()[:10]
    top_categories = Category.objects.filter(is_active=True)[:7]
    latest_products = Product.objects.select_related('category').order_by('-created_at')[:2]
    banners = Banner.objects.select_related('product_1__category').order_by('id')
    return render(request, 'front/index.html', {
        'categories': categories,
        'top_categories': top_categories,
        'product_sections': grouped_products(limit=8),
        'latest_products': latest_products,
        'banners': banners,
        'wishlist_ids': _wishlist_ids_for_user(request.user),
    })


def product_detail(request, code):
    product = get_object_or_404(Product, code=code)
    return render(request, 'front/detail.html', {'product': product, 'wishlist_ids': _wishlist_ids_for_user(request.user)})


def all_products(request):
    q = request.GET.get('q', '').strip()
    category = request.GET.get('category')
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    price_range = request.GET.get('price', '')

    if price_range and not (min_price or max_price):
        found = re.findall(r"\d+(?:\.\d+)?", price_range)
        if len(found) >= 2:
            min_price, max_price = found[0], found[1]
        elif len(found) == 1:
            min_price = found[0]

    products = Product.objects.select_related('category').order_by('-created_at')
    if q:
        products = products.filter(
            Q(name__icontains=q)
            | Q(name_ru__icontains=q)
            | Q(name_en__icontains=q)
            | Q(description__icontains=q)
            | Q(description_ru__icontains=q)
            | Q(description_en__icontains=q)
            | Q(category__name__icontains=q)
            | Q(category__name_ru__icontains=q)
            | Q(category__name_en__icontains=q)
        )
    if category:
        products = products.filter(category_id=category)
    if min_price:
        try:
            products = products.filter(price__gte=float(min_price))
        except (ValueError, TypeError):
            pass
    if max_price:
        try:
            products = products.filter(price__lte=float(max_price))
        except (ValueError, TypeError):
            pass

    categories = Category.objects.all()
    page_obj = Paginator(products, PRODUCTS_PER_PAGE).get_page(request.GET.get('page'))
    return render(request, 'front/all-products.html', {
        'products': page_obj,
        'page_obj': page_obj,
        'categories': categories,
        'wishlist_ids': _wishlist_ids_for_user(request.user),
    })


def category_filter(request, category_id):
    category = get_object_or_404(Category, id=category_id)
    products = (
        Product.objects.filter(category=category)
        .select_related('category')
        .order_by('-created_at')
    )
    page_obj = Paginator(products, PRODUCTS_PER_PAGE).get_page(request.GET.get('page'))
    return render(request, 'front/category_filter.html', {
        'products': page_obj,
        'page_obj': page_obj,
        'category': category,
        'wishlist_ids': _wishlist_ids_for_user(request.user),
    })


def register(request):
    if request.method != 'POST':
        return render(request, 'front/register.html')
    username = request.POST.get('username')
    phone = request.POST.get('phone')
    password = request.POST.get('password')
    confirm = request.POST.get('confirm_password')
    if not username or not password or password != confirm:
        return render(request, 'front/register.html', {'error': _('Ma`lumotlarni to`g`ri to`ldiring')})
    if User.objects.filter(username=username).exists():
        return render(request, 'front/register.html', {'error': _('Bu login allaqachon band')})
    try:
        user = User.objects.create_user(username=username, password=password)
    except IntegrityError:
        # Ikki so'rov bir vaqtda bir xil login bilan keldi.
        return render(request, 'front/register.html', {'error': _('Bu login allaqachon band')})
    user.phone = phone
    user.save(update_fields=['phone'])
    user = authenticate(username=username, password=password)
    if user:
        login(request, user)
        request.session.set_expiry(60 * 60 * 24 * 30)
    return redirect('index')


def log_in(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(username=username, password=password)
        if user:
            login(request, user)
            request.session.set_expiry(60 * 60 * 24 * 30)
            return redirect('index')
        return render(request, 'front/login.html', {'error': _('Noto`g`ri login yoki parol')})
    return render(request, 'front/login.html')


def log_out(request):
    logout(request)
    return redirect('index')


@login_required(login_url='login')
def profile(request):
    if request.method == 'POST':
        u = request.user
        new_username = request.POST.get('username', u.username)
        if new_username != u.username:
            if User.objects.filter(username=new_username).exists():
                return render(request, 'front/profile.html', {
                    'orders': Cart.objects.filter(user=request.user).exclude(status=1).prefetch_related('cartproduct_set__product').order_by('-date'),
                    'error': _('Bu username allaqachon mavjud')
                })
            u.username = new_username
        u.first_name = request.POST.get('first_name', u.first_name)
        u.last_name = request.POST.get('last_name', u.last_name)
        u.phone = request.POST.get('phone', u.phone)
        u.address = request.POST.get('address', u.address)
        if request.FILES.get('photo'):
            u.photo = request.FILES.get('photo')
        try:
            u.save()
        except IntegrityError:
            return render(request, 'front/profile.html', {
                'orders': Cart.objects.filter(user=request.user).exclude(status=1).prefetch_related('cartproduct_set__product').order_by('-date'),
                'error': _('Bu username allaqachon mavjud')
            })
    # show user's past orders (exclude active cart status=1)
    orders = (
        Cart.objects.filter(user=request.user)
        .exclude(status=1)
        .prefetch_related('cartproduct_set__product')
        .order_by('-date')
    )
    return render(request, 'front/profile.html', {
        'orders': orders,
    })


@login_required(login_url='login')
def add_wishlist(request, product_code):
    product = get_object_or_404(Product, code=product_code)
    wishlist_obj, created = add_to_wishlist(request.user, product)
    if created:
        messages.success(request, _("Saqlanganlarga qo'shildi"))
    return redirect(request.META.get('HTTP_REFERER', 'index'))


@login_required(login_url='login')
def delete_wishlist(request, product_code):
    product = get_object_or_404(Product, code=product_code)
    deleted, _details = WishList.objects.filter(user=request.user, product=product).delete()
    if deleted:
        messages.success(request, _("Saqlanganlardan olib tashlandi"))
    return redirect(request.META.get('HTTP_REFERER', 'index'))


@login_required(login_url='login')
def wishlist(request):
    items = WishList.objects.filter(user=request.user).select_related('product')
    wishlist_ids = [item.product_id for item in items]
    return render(request, 'front/wishlist.html', {
        'wishlist_products': items,
        'wishlist_ids': wishlist_ids,
    })


def _get_or_create_cart(user):
    return get_or_create_active_cart(user)


@login_required(login_url='login')
def cart(request):
    cart_id = _get_or_create_cart(request.user).pk
    cart = Cart.objects.prefetch_related('cartproduct_set__product').get(pk=cart_id)
    cart_products = cart.items_with_product()
    return render(request, 'front/cart.html', {
        'cart_products': cart_products,
        'discount_total_price': cart.discount_total_price,
    })


@login_required(login_url='login')
def add_to_cart(request, product_code):
    product = get_object_or_404(Product, code=product_code)
    cart = _get_or_create_cart(request.user)
    try:
        add_to_cart_service(cart, product, 1)
    except OrderError as exc:
        messages.error(request, _(exc.message))
    else:
        messages.success(request, _("Savatga qo'shildi"))
    return redirect(request.META.get('HTTP_REFERER', 'index'))


@login_required(login_url='login')
def cart_product_count_pilus(request, cartproduct_code):
    cp = get_object_or_404(
        CartProduct, code=cartproduct_code, cart__user=request.user, cart__status=1
    )
    try:
        add_to_cart_service(cp.cart, cp.product, 1)
    except OrderError as exc:
        messages.error(request, _(exc.message))
    else:
        messages.success(request, _("Savat yangilandi"))
    return redirect('cart')


@login_required(login_url='login')
def cart_product_count_minus(request, cartproduct_code):
    cp = get_object_or_404(
        CartProduct, code=cartproduct_code, cart__user=request.user, cart__status=1
    )
    with transaction.atomic():
        locked = CartProduct.objects.select_for_update().filter(pk=cp.pk).first()
        if locked is None:
            return redirect('cart')
        if locked.count > 1:
            locked.count -= 1
            locked.save(update_fields=['count'])
        else:
            locked.delete()
    messages.success(request, _("Savat yangilandi"))
    return redirect('cart')


@login_required(login_url='login')
def cart_personal(request):
    cart_id = _get_or_create_cart(request.user).pk
    cart = Cart.objects.prefetch_related('cartproduct_set__product').get(pk=cart_id)
    cart_products = cart.items_with_product()
    if request.method == 'POST':
        u = request.user
        new_username = request.POST.get('username', u.username)
        if new_username != u.username:
            if User.objects.filter(username=new_username).exists():
                return render(request, 'front/cart-personal.html', {
                    'cart': cart,
                    'cart_products': cart_products,
                    'error': _('Bu username allaqachon mavjud')
                })
            u.username = new_username
        u.address = request.POST.get('address', u.address)
        u.phone = request.POST.get('phone', u.phone)
        try:
            u.save()
        except IntegrityError:
            return render(request, 'front/cart-personal.html', {
                'cart': cart,
                'cart_products': cart_products,
                'error': _('Bu username allaqachon mavjud')
            })
        latitude = request.POST.get('latitude', '').strip()
        longitude = request.POST.get('longitude', '').strip()
        if latitude and longitude:
            try:
                float(latitude)
                float(longitude)
            except (TypeError, ValueError):
                request.session.pop('order_latitude', None)
                request.session.pop('order_longitude', None)
            else:
                request.session['order_latitude'] = latitude
                request.session['order_longitude'] = longitude
        else:
            request.session.pop('order_latitude', None)
            request.session.pop('order_longitude', None)
        return redirect('order', cart_code=cart.code)
    return render(request, 'front/cart-personal.html', {
        'cart': cart,
        'cart_products': cart_products,
    })


@login_required(login_url='login')
def order(request, cart_code):
    latitude = request.session.pop('order_latitude', None)
    longitude = request.session.pop('order_longitude', None)
    try:
        cart_obj, already_processed = place_order(
            user=request.user,
            cart_code=cart_code,
            latitude=latitude,
            longitude=longitude,
        )
    except OrderError as exc:
        messages.error(request, _(exc.message))
        return redirect('cart')

    cart = Cart.objects.prefetch_related('cartproduct_set__product').get(pk=cart_obj.pk)
    return render(request, 'front/thank-you.html', {
        'cart': cart,
        'cart_products': cart.items_with_product(),
    })


@login_required(login_url='login')
def cancel_order(request, cart_code):
    if request.method != 'POST':
        return redirect('profile')

    wants_json = request.headers.get('x-requested-with') == 'XMLHttpRequest'

    reason = request.POST.get('reason', '').strip()
    try:
        cart, _already_cancelled = cancel_order_service(
            user=request.user, cart_code=cart_code, reason=reason
        )
    except OrderError as exc:
        error_message = _(exc.message)
        if wants_json:
            return JsonResponse({'ok': False, 'error': error_message}, status=400)
        messages.error(request, error_message)
        return redirect('profile')

    if wants_json:
        return JsonResponse({'ok': True})
    messages.success(request, _("Buyurtma bekor qilindi"))
    return redirect('profile')


@login_required(login_url='login')
def orders(request):
    orders = (
        Cart.objects.filter(user=request.user)
        .exclude(status=1)
        .prefetch_related('cartproduct_set__product')
        .order_by('-date')
    )
    return render(request, 'front/orders.html', {'orders': orders})


@login_required(login_url='login')
def add_review(request, cart_code):
    if request.method != 'POST':
        return JsonResponse({'ok': False, 'error': _("Faqat POST so'rov qabul qilinadi")}, status=405)

    cart = get_object_or_404(Cart, code=cart_code, user=request.user)
    if cart.status != 4:
        return JsonResponse({'ok': False, 'error': _("Sharh faqat yetkazilgan buyurtma uchun qoldiriladi")}, status=400)
    if hasattr(cart, 'review'):
        return JsonResponse({'ok': False, 'error': _("Bu buyurtma uchun sharh allaqachon qoldirilgan")}, status=400)

    try:
        rating = int(request.POST.get('rating', 0))
    except (TypeError, ValueError):
        rating = 0
    if rating < 1 or rating > 5:
        return JsonResponse({'ok': False, 'error': _("Reyting 1 dan 5 gacha bo'lishi kerak")}, status=400)

    comment = request.POST.get('comment', '').strip()[:2000]
    try:
        with transaction.atomic():
            OrderReview.objects.get_or_create(
                cart=cart,
                defaults={
                    'user': request.user,
                    'rating': rating,
                    'comment': comment,
                },
            )
    except IntegrityError:
        # Parallel so'rovlarda sharh ikki marta yozilmadi.
        pass
    return JsonResponse({'ok': True})


def thank_you(request):
    return render(request, 'front/thank-you.html')


def download_app(request):
    """Android / iPhone / Web uchun yuklab olish sahifasi."""
    return render(request, 'front/download.html')