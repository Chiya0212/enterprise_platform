from django.contrib import admin

from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "action", "resource", "actor", "ip_address")
    list_filter = ("action",)
    search_fields = ("resource", "actor__email")
    readonly_fields = ("created_at", "updated_at")
