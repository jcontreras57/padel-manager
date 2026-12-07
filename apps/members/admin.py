from django.contrib import admin

from .models import Member


@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ("member_number", "last_name", "first_name", "dni", "phone", "is_active")
    search_fields = ("member_number", "first_name", "last_name", "dni", "phone")
    list_filter = ("is_active", "join_date")
    readonly_fields = ("created_at", "updated_at", "deactivated_at")

    def get_queryset(self, request):
        return Member.all_objects.all()
