from django.contrib import admin

from .models import ProcessRun


@admin.register(ProcessRun)
class ProcessRunAdmin(admin.ModelAdmin):
    list_display = ("process_name", "started_at", "finished_at", "status", "processed_count")
    list_filter = ("status", "process_name")
    readonly_fields = ("process_name", "started_at", "finished_at", "status", "processed_count", "error_message")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
