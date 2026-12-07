from django.contrib import admin

from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "actor", "action", "entity", "object_id", "result")
    list_filter = ("result", "entity", "action")
    search_fields = ("actor__username", "entity", "object_id", "action")
    readonly_fields = (
        "actor",
        "action",
        "entity",
        "object_id",
        "changes",
        "result",
        "ip_address",
        "created_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
