from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("login/", views.PlatformLoginView.as_view(), name="login"),
    path("logout/", views.PlatformLogoutView.as_view(), name="logout"),
    path("signup/", views.SignUpView.as_view(), name="signup"),
    path("profile/", views.ProfileView.as_view(), name="profile"),
    path("password/", views.PlatformPasswordChangeView.as_view(), name="password-change"),
    path("api-keys/", views.APIKeyListView.as_view(), name="api-keys"),
]
