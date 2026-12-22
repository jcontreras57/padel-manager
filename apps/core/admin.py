from django.contrib import admin

from .models import ClubConfig


@admin.register(ClubConfig)
class ClubConfigAdmin(admin.ModelAdmin):
    list_display = ("name", "city", "phone", "slot_minutes", "confirmation_minutes", "max_advance_days")
    readonly_fields = ("updated_at",)

    def has_add_permission(self, request):
        return not ClubConfig.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
