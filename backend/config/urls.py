"""Root URL configuration for django-vue-marketplace."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from config.metrics import metrics_view
from shared_kernel.presentation.throttling import throttled_admin_login
from shared_kernel.presentation.views import HealthCheckAPIView

urlpatterns = [
    path("health/", HealthCheckAPIView.as_view(), name="health-check"),
    path("metrics", metrics_view, name="metrics"),
    path("admin/login/", throttled_admin_login),
    path("admin/", admin.site.urls),
    path("api/schema/", SpectacularAPIView.as_view(), name="openapi-schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="openapi-schema"),
        name="swagger-ui",
    ),
    path("api/v1/auth/", include("apps.accounts.presentation.urls")),
    path("api/v1/vendors/", include("apps.vendors.presentation.urls")),
    path("api/v1/catalog/", include("apps.catalog.presentation.urls")),
    path("api/v1/inventory/", include("apps.inventory.presentation.urls")),
    path("api/v1/cart/", include("apps.cart.presentation.urls")),
    path("api/v1/orders/", include("apps.orders.presentation.urls")),
    path("api/v1/payments/", include("apps.payments.presentation.urls")),
    path("api/v1/reviews/", include("apps.reviews.presentation.urls")),
    path("api/v1/notifications/", include("apps.notifications.presentation.urls")),
    path("api/v1/payouts/", include("apps.payouts.presentation.urls")),
    path("api/v1/audit/", include("apps.audit.presentation.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
