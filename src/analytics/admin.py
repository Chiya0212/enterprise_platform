from django.contrib import admin

from .models import Event, KPISnapshot, Report


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("name", "actor", "tenant", "created_at")
    list_filter = ("name",)


admin.site.register([KPISnapshot, Report])
