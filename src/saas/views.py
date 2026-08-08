"""SaaS console MVT views."""
from django import forms
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.views.generic import DetailView, ListView

from src.accounts.forms import BootstrapMixin

from .models import Plan, Tenant
from .services import SeatLimitExceeded, TenantService


class TenantForm(BootstrapMixin, forms.Form):
    name = forms.CharField(max_length=140, label="Workspace name")
    plan = forms.ModelChoiceField(queryset=Plan.objects.all(), required=False)


class PlanListView(ListView):
    template_name = "saas/plans.html"
    context_object_name = "plans"
    queryset = Plan.objects.all()


class TenantListView(LoginRequiredMixin, ListView):
    template_name = "saas/tenants.html"
    context_object_name = "tenants"
    paginate_by = 12

    def get_queryset(self):
        qs = Tenant.objects.select_related("owner").prefetch_related("subscriptions__plan")
        if not self.request.user.has_platform_role("admin"):
            qs = qs.filter(memberships__user=self.request.user)
        return qs.distinct()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["form"] = TenantForm()
        return context

    def post(self, request, *args, **kwargs):
        form = TenantForm(request.POST)
        if form.is_valid():
            tenant = TenantService().provision(
                request.user, form.cleaned_data["name"], form.cleaned_data.get("plan")
            )
            messages.success(request, f"Workspace {tenant.name} provisioned.")
        else:
            messages.error(request, "Please provide a valid workspace name.")
        return redirect("saas:tenants")


class TenantDetailView(LoginRequiredMixin, DetailView):
    template_name = "saas/tenant_detail.html"
    context_object_name = "tenant"
    slug_field = "slug"
    slug_url_kwarg = "slug"

    def get_queryset(self):
        qs = Tenant.objects.prefetch_related("memberships__user", "usage", "subscriptions__plan")
        if not self.request.user.has_platform_role("admin"):
            qs = qs.filter(memberships__user=self.request.user)
        return qs.distinct()

    def post(self, request, *args, **kwargs):
        from django.contrib.auth import get_user_model

        tenant = self.get_object()
        email = request.POST.get("email", "").strip().lower()
        user = get_user_model().objects.filter(email=email).first()
        if not user:
            messages.error(request, "No platform user with that email.")
        else:
            try:
                TenantService().add_member(tenant, user, request.POST.get("role", "member"))
                messages.success(request, f"{email} added to {tenant.name}.")
            except SeatLimitExceeded as exc:
                messages.error(request, str(exc))
        return redirect("saas:tenant-detail", slug=tenant.slug)
