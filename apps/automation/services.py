from django.db import transaction
from django.utils import timezone

from apps.audit.services import log_event
from apps.bookings.models import Booking

from .models import ProcessRun


def expire_pending_bookings(now=None):
    """Caduca las reservas pendientes vencidas y libera sus franjas.

    Es idempotente: las reservas ya caducadas no vuelven a procesarse.
    """
    now = now or timezone.now()
    run = ProcessRun.objects.create(process_name="expire_pending_bookings")
    processed = 0

    try:
        with transaction.atomic():
            pending = list(
                Booking.objects.select_for_update(skip_locked=True).filter(
                    status=Booking.Status.PENDING,
                    expires_at__isnull=False,
                    expires_at__lte=now,
                )
            )
            for booking in pending:
                booking.status = Booking.Status.EXPIRED
                booking.expired_at = now
                booking.save(update_fields=["status", "expired_at"])
                log_event(
                    actor=None,
                    action="EXPIRE",
                    entity="Booking",
                    object_id=booking.pk,
                    changes={"status": "EXPIRED", "expired_at": now.isoformat()},
                )
                processed += 1

        run.status = ProcessRun.Status.OK
        run.processed_count = processed
        run.finished_at = timezone.now()
        run.save(update_fields=["status", "processed_count", "finished_at"])
    except Exception as exc:
        run.status = ProcessRun.Status.ERROR
        run.error_message = str(exc)
        run.finished_at = timezone.now()
        run.save(update_fields=["status", "error_message", "finished_at"])
        raise

    return run
