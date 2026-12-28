from django.db.models import Count
from django.utils import timezone

from apps.bookings.models import Booking
from apps.core.models import ClubConfig
from apps.courts.models import Court


def _minutes_between(start, end):
    start_minutes = start.hour * 60 + start.minute
    end_minutes = end.hour * 60 + end.minute
    return max(0, end_minutes - start_minutes)


def reservation_rows(date_from, date_to, court_id=None, status=None):
    queryset = (
        Booking.objects.select_related("member", "court")
        .filter(start_at__date__range=(date_from, date_to))
        .order_by("start_at")
    )
    if court_id:
        queryset = queryset.filter(court_id=court_id)
    if status:
        queryset = queryset.filter(status=status)
    return queryset


def reservation_summary(queryset):
    rows = (
        queryset.values("status")
        .annotate(total=Count("id"))
        .order_by("status")
    )
    labels = dict(Booking.Status.choices)
    return [
        {"status": row["status"], "label": labels.get(row["status"], row["status"]), "total": row["total"]}
        for row in rows
    ]


def occupancy_report(date_from, date_to, court_id=None):
    config = ClubConfig.get_solo()
    courts = Court.objects.all()
    if court_id:
        courts = courts.filter(pk=court_id)

    days = max(0, (date_to - date_from).days + 1)
    daily_minutes = _minutes_between(config.opening_time, config.closing_time)
    available_per_court = days * daily_minutes

    rows = []
    total_occupied = 0
    for court in courts:
        confirmed = Booking.objects.filter(
            court=court,
            status=Booking.Status.CONFIRMED,
            start_at__date__range=(date_from, date_to),
        )
        occupied = sum(
            max(0, (booking.end_at - booking.start_at).total_seconds() / 60)
            for booking in confirmed
        )
        percentage = (occupied / available_per_court * 100) if available_per_court else 0
        rows.append(
            {
                "court": court,
                "bookings": confirmed.count(),
                "occupied_minutes": round(occupied, 1),
                "available_minutes": available_per_court,
                "occupancy": round(percentage, 1),
            }
        )
        total_occupied += occupied

    total_available = available_per_court * len(rows)
    total_occupancy = (total_occupied / total_available * 100) if total_available else 0
    return {
        "rows": rows,
        "days": days,
        "daily_minutes": daily_minutes,
        "total_occupied": round(total_occupied, 1),
        "total_available": total_available,
        "total_occupancy": round(total_occupancy, 1),
        "config": config,
    }
