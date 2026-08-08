from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import api_views

router = DefaultRouter()
router.register("categories", api_views.CategoryViewSet, basename="category")
router.register("products", api_views.ProductViewSet, basename="product")
router.register("orders", api_views.OrderViewSet, basename="order")

urlpatterns = [
    path("checkout/", api_views.CheckoutAPIView.as_view(), name="api-checkout"),
    path("", include(router.urls)),
]
