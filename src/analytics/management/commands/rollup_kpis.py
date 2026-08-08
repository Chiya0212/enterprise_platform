"""Nightly cron entrypoint: materialise KPI snapshots."""
from django.core.management.base import BaseCommand
from django.utils import timezone

from src.analytics.services import AnalyticsService


class Command(BaseCommand):
    help = "Aggregate raw events and orders into KPI snapshots."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=1)

    def handle(self, *args, **options):
        service = AnalyticsService()
        today = timezone.localdate()
        for offset in range(options["days"]):
            snapshot = service.rollup(today - timezone.timedelta(days=offset))
            self.stdout.write(f"rolled up {snapshot.captured_for}: revenue={snapshot.revenue}")
        self.stdout.write(self.style.SUCCESS("KPI rollup complete."))
