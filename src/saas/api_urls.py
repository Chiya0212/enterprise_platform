from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import api_views

router = DefaultRouter()
router.register("plans", api_views.PlanViewSet, basename="plan")
router.register("tenants", api_views.TenantViewSet, basename="tenant")
router.register("subscriptions", api_views.SubscriptionViewSet, basename="subscription")
router.register("usage", api_views.UsageViewSet, basename="usage")

urlpatterns = [path("", include(router.urls))]
