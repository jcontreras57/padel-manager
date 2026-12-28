from django.contrib import admin

from .models import Booking


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("id", "court", "member", "start_at", "end_at", "status")
    list_filter = ("status", "court")
    search_fields = ("member__first_name", "member__last_name", "member__member_number", "court__name")
    date_hierarchy = "start_at"
    readonly_fields = ("created_at", "confirmed_at", "cancelled_at", "expired_at")
