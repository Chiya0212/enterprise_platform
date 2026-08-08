from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import api_views

router = DefaultRouter()
router.register("services", api_views.ServiceViewSet, basename="service")
router.register("routes", api_views.RouteViewSet, basename="route")
router.register("calls", api_views.UpstreamCallViewSet, basename="call")
router.register("breakers", api_views.CircuitBreakerViewSet, basename="breaker")

urlpatterns = [path("", include(router.urls))]
