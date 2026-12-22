from datetime import datetime, timedelta

from django.utils import timezone

from apps.core.models import ClubConfig
from apps.courts.models import Court

from .models import Booking


def get_availability(day, court_id=None):
    config = ClubConfig.get_solo()
    courts = Court.objects.all()
    if court_id:
        courts = courts.filter(pk=court_id)

    tz = timezone.get_current_timezone()
    opening = timezone.make_aware(datetime.combine(day, config.opening_time), tz)
    closing = timezone.make_aware(datetime.combine(day, config.closing_time), tz)
    slot_delta = timedelta(minutes=config.slot_minutes)

    result = []
    for court in courts:
        bookings = list(
            Booking.objects.filter(
                court=court,
                status__in=[Booking.Status.PENDING, Booking.Status.CONFIRMED],
                start_at__lt=closing,
                end_at__gt=opening,
            )
        )
        slots = []
        current = opening
        while current + slot_delta <= closing:
            end = current + slot_delta
            match = next((b for b in bookings if b.start_at < end and b.end_at > current), None)
            slots.append(
                {
                    "start": current,
                    "end": end,
                    "status": match.status.lower() if match else "free",
                    "booking": match,
                }
            )
            current = end
        result.append({"court": court, "slots": slots})
    return result, config
