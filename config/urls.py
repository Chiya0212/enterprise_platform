"""Root URL configuration - MVT pages + versioned REST API + OpenAPI docs."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

urlpatterns = [
    path("admin/", admin.site.urls),
    # MVT (server rendered) surfaces
    path("", include("src.core.urls")),
    path("accounts/", include("src.accounts.urls")),
    path("shop/", include("src.ecommerce.urls")),
    path("saas/", include("src.saas.urls")),
    path("gateway/", include("src.gateway.urls")),
    path("analytics/", include("src.analytics.urls")),
    # REST API v1
    path("api/v1/auth/", include("src.accounts.api_urls")),
    path("api/v1/commerce/", include("src.ecommerce.api_urls")),
    path("api/v1/saas/", include("src.saas.api_urls")),
    path("api/v1/gateway/", include("src.gateway.api_urls")),
    path("api/v1/analytics/", include("src.analytics.api_urls")),
    path("api/v1/ops/", include("src.core.api_urls")),
    # OpenAPI / Swagger
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
