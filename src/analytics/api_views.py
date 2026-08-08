from drf_spectacular.utils import extend_schema
from rest_framework import mixins, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Event, KPISnapshot, Report
from .serializers import EventSerializer, KPISnapshotSerializer, ReportSerializer
from .services import AnalyticsService


@extend_schema(tags=["Analytics"])
class EventViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, viewsets.GenericViewSet):
    queryset = Event.objects.select_related("actor")
    serializer_class = EventSerializer

    def perform_create(self, serializer):
        serializer.save(actor=self.request.user)


@extend_schema(tags=["Analytics"])
class KPIViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = KPISnapshot.objects.all()
    serializer_class = KPISnapshotSerializer


@extend_schema(tags=["Analytics"])
class ReportViewSet(viewsets.ModelViewSet):
    serializer_class = ReportSerializer

    def get_queryset(self):
        return Report.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


@extend_schema(tags=["Analytics"], description="Conversion funnel over the trailing window.")
class FunnelAPIView(APIView):
    def get(self, request):
        days = int(request.query_params.get("days", 30))
        service = AnalyticsService()
        return Response({"funnel": service.funnel(days), "revenue": service.revenue_series()})
