from django.contrib import admin

from .models import Court


@admin.register(Court)
class CourtAdmin(admin.ModelAdmin):
    list_display = ("name", "court_type", "surface", "is_active")
    search_fields = ("name", "surface")
    list_filter = ("court_type", "is_active")
    readonly_fields = ("created_at", "updated_at", "deactivated_at")

    def get_queryset(self, request):
        return Court.all_objects.all()
