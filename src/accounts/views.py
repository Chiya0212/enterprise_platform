"""Authentication and profile MVT views (all class-based)."""
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView, PasswordChangeView
from django.contrib.messages.views import SuccessMessageMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView, UpdateView

from src.core.models import AuditLog

from .forms import LoginForm, ProfileForm, SignUpForm
from .models import APIKey


class PlatformLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        response = super().form_valid(form)
        AuditLog.record(self.request, AuditLog.Action.LOGIN, "accounts.User")
        return response


class PlatformLogoutView(LogoutView):
    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            AuditLog.record(request, AuditLog.Action.LOGOUT, "accounts.User")
        return super().dispatch(request, *args, **kwargs)


class SignUpView(SuccessMessageMixin, CreateView):
    template_name = "accounts/signup.html"
    form_class = SignUpForm
    success_url = reverse_lazy("core:dashboard")
    success_message = "Welcome aboard, %(email)s!"

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        AuditLog.record(self.request, AuditLog.Action.CREATE, "accounts.User", email=self.object.email)
        return response


class ProfileView(LoginRequiredMixin, SuccessMessageMixin, UpdateView):
    template_name = "accounts/profile.html"
    form_class = ProfileForm
    success_url = reverse_lazy("accounts:profile")
    success_message = "Profile updated."

    def get_object(self, queryset=None):
        return self.request.user


class PlatformPasswordChangeView(LoginRequiredMixin, SuccessMessageMixin, PasswordChangeView):
    template_name = "accounts/password_change.html"
    success_url = reverse_lazy("accounts:profile")
    success_message = "Password rotated."


class APIKeyListView(LoginRequiredMixin, ListView):
    template_name = "accounts/api_keys.html"
    context_object_name = "api_keys"

    def get_queryset(self):
        return APIKey.objects.filter(user=self.request.user)

    def post(self, request, *args, **kwargs):
        from django.contrib import messages
        from django.shortcuts import redirect

        label = request.POST.get("label", "default")
        _, raw = APIKey.issue(request.user, label)
        AuditLog.record(request, AuditLog.Action.CREATE, "accounts.APIKey", label=label)
        messages.success(request, f"API key created. Copy it now, it will not be shown again: {raw}")
        return redirect("accounts:api-keys")
