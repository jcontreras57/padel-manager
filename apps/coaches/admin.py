from django.contrib import admin

from .models import Coach, CoachAvailability


class CoachAvailabilityInline(admin.TabularInline):
    model = CoachAvailability
    extra = 1


@admin.register(Coach)
class CoachAdmin(admin.ModelAdmin):
    list_display = ("last_name", "first_name", "dni", "specialty", "is_active")
    search_fields = ("first_name", "last_name", "dni", "specialty")
    list_filter = ("is_active",)
    readonly_fields = ("created_at", "updated_at", "deactivated_at")
    inlines = [CoachAvailabilityInline]

    def get_queryset(self, request):
        return Coach.all_objects.all()
