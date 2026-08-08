from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView, TokenVerifyView

from . import api_views

urlpatterns = [
    path("register/", api_views.RegisterAPIView.as_view(), name="api-register"),
    path("me/", api_views.MeAPIView.as_view(), name="api-me"),
    path("token/", TokenObtainPairView.as_view(), name="token-obtain"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("token/verify/", TokenVerifyView.as_view(), name="token-verify"),
]
