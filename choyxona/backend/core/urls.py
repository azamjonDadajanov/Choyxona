from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView


def health(_request):
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health, name="health"),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    path("api/auth/", include("apps.users.auth_urls")),
    path("api/", include("apps.users.urls")),
    path("api/", include("apps.restaurants.urls")),
    path("api/", include("apps.menu.urls")),
    path("api/", include("apps.warehouse.urls")),
    path("api/", include("apps.recipes.urls")),
    path("api/", include("apps.tables.urls")),
    path("api/", include("apps.reservations.urls")),
    path("api/", include("apps.orders.urls")),
    path("api/", include("apps.payments.urls")),
    path("api/", include("apps.expenses.urls")),
    path("api/", include("apps.reviews.urls")),
    path("api/", include("apps.notifications.urls")),
    path("api/", include("apps.reports.urls")),
    path("api/bot/", include("apps.notifications.bot_urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

admin.site.site_header = "Choyxona Administration"
admin.site.site_title = "Choyxona Admin"
admin.site.index_title = "Restaurant management"
