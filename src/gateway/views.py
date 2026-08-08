"""Gateway console MVT views."""
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Avg, Count
from django.views.generic import DetailView, ListView

from .models import Route, Service, UpstreamCall


class ServiceListView(LoginRequiredMixin, ListView):
    template_name = "gateway/services.html"
    context_object_name = "services"

    def get_queryset(self):
        return (
            Service.objects.prefetch_related("routes")
            .annotate(route_count=Count("routes"))
            .order_by("name")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["recent_calls"] = UpstreamCall.objects.select_related("route__service")[:25]
        context["latency"] = round(
            UpstreamCall.objects.aggregate(v=Avg("latency_ms"))["v"] or 0, 2
        )
        return context


class ServiceDetailView(LoginRequiredMixin, DetailView):
    template_name = "gateway/service_detail.html"
    context_object_name = "service"
    queryset = Service.objects.prefetch_related("routes", "routes__calls")


class RouteListView(LoginRequiredMixin, ListView):
    template_name = "gateway/routes.html"
    context_object_name = "routes"
    queryset = Route.objects.select_related("service")
    paginate_by = 20
