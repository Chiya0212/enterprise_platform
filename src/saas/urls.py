from django.urls import path

from . import views

app_name = "saas"

urlpatterns = [
    path("", views.TenantListView.as_view(), name="tenants"),
    path("plans/", views.PlanListView.as_view(), name="plans"),
    path("t/<slug:slug>/", views.TenantDetailView.as_view(), name="tenant-detail"),
]
