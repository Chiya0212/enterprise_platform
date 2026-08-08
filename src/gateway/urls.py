from django.urls import path

from . import views

app_name = "gateway"

urlpatterns = [
    path("", views.ServiceListView.as_view(), name="services"),
    path("routes/", views.RouteListView.as_view(), name="routes"),
    path("s/<uuid:pk>/", views.ServiceDetailView.as_view(), name="service-detail"),
]
