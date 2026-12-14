from pathlib import Path

from django.conf.urls.i18n import i18n_patterns
from django.contrib import admin
from django.http import FileResponse, Http404
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi


def service_worker(request):
    """Service worker'ni sayt ildizidan beradi.

    Brauzer service worker faqat o'zi yuklangan papka doirasida ishlaydi.
    `/static/sw.js` manzili scope'ni `/static/` bilan cheklab qo'yardi, shu
    sababli skript `/sw.js` orqali beriladi va butun saytni keshlay oladi.
    """

    path_ = Path(settings.BASE_DIR) / 'static' / 'sw.js'
    if not path_.exists():
        raise Http404('Service worker topilmadi')
    response = FileResponse(path_.open('rb'), content_type='application/javascript')
    response['Service-Worker-Allowed'] = '/'
    response['Cache-Control'] = 'no-cache'
    return response


schema_view = get_schema_view(
    openapi.Info(
        title="Tomchi API",
        default_version='v1',
        description="Tomchi shampun ishlab chiqarish korxonasining REST API",
        terms_of_service="https://www.google.com/policies/terms/",
        contact=openapi.Contact(email="contact@snippets.local"),
        license=openapi.License(name="BSD License"),
    ),
    public=True,
    permission_classes=[permissions.AllowAny],
)

urlpatterns = [
    path('sw.js', service_worker, name='service-worker'),
    path('admin/', admin.site.urls),
    path('api/', include('main.api_urls')),
    path('i18n/', include('django.conf.urls.i18n')),
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
]

urlpatterns += i18n_patterns(
    path("", include("main.urls")),
    prefix_default_language=False,
)

if settings.DEBUG:
    # Developer server statik fayllarni o'zi beradi; bu yerda faqat media.
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
