"""Analytics MVT views with chart-ready JSON context."""
import json

from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, TemplateView

from .models import Event
from .services import AnalyticsService


class AnalyticsDashboardView(LoginRequiredMixin, TemplateView):
    template_name = "analytics/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        service = AnalyticsService()
        series = service.revenue_series()
        context.update(
            series_json=json.dumps(series),
            funnel=service.funnel(),
            events_per_day=json.dumps(
                [
                    {"day": row["day"].isoformat(), "total": row["total"]}
                    for row in service.events_per_day()
                ]
            ),
            total_events=Event.objects.count(),
        )
        return context


class EventListView(LoginRequiredMixin, ListView):
    template_name = "analytics/events.html"
    context_object_name = "events"
    paginate_by = 30

    def get_queryset(self):
        qs = Event.objects.select_related("actor", "tenant")
        name = self.request.GET.get("name")
        return qs.filter(name=name) if name else qs
