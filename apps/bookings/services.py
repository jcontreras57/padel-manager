from datetime import datetime, timedelta

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.audit.services import log_event
from apps.core.models import ClubConfig
from apps.courts.models import Court

from .models import Booking

ACTIVE_STATUSES = (Booking.Status.PENDING, Booking.Status.CONFIRMED)


def _actor_value(actor):
    return actor if getattr(actor, "is_authenticated", False) else None


def _validate_base(member, court):
    if not member.is_active:
        raise ValidationError("El socio no está activo.")
    if not court.is_active:
        raise ValidationError("La pista no está activa.")


def _validate_times(config, start_at, end_at):
    if end_at <= start_at:
        raise ValidationError("La hora de fin debe ser posterior a la de inicio.")

    now = timezone.now()
    if start_at < now:
        raise ValidationError("No se puede reservar en el pasado.")

    local_start = timezone.localtime(start_at)
    local_end = timezone.localtime(end_at)
    if local_start.date() != local_end.date():
        raise ValidationError("La reserva no puede cruzar la medianoche.")

    max_day = timezone.localdate() + timedelta(days=config.max_advance_days)
    if local_start.date() > max_day:
        raise ValidationError("La fecha supera la antelación máxima permitida.")

    tz = timezone.get_current_timezone()
    opening = timezone.make_aware(datetime.combine(local_start.date(), config.opening_time), tz)
    closing = timezone.make_aware(datetime.combine(local_start.date(), config.closing_time), tz)
    if start_at < opening or end_at > closing:
        raise ValidationError("La reserva está fuera del horario del club.")


def _check_overlap(court, start_at, end_at, exclude_pk=None):
    query = Booking.objects.filter(
        court=court,
        status__in=ACTIVE_STATUSES,
        start_at__lt=end_at,
        end_at__gt=start_at,
    )
    if exclude_pk:
        query = query.exclude(pk=exclude_pk)
    if query.exists():
        raise ValidationError("La pista ya tiene una reserva en esa franja.")


def create_booking(*, member, court, start_at, end_at, actor, notes=""):
    config = ClubConfig.get_solo()
    _validate_base(member, court)
    _validate_times(config, start_at, end_at)

    try:
        with transaction.atomic():
            locked_court = Court.all_objects.select_for_update().get(pk=court.pk)
            if not locked_court.is_active:
                raise ValidationError("La pista no está activa.")
            _check_overlap(locked_court, start_at, end_at)

            expires_at = timezone.now() + timedelta(minutes=config.confirmation_minutes)
            booking = Booking.objects.create(
                member=member,
                court=locked_court,
                start_at=start_at,
                end_at=end_at,
                status=Booking.Status.PENDING,
                created_by=_actor_value(actor),
                expires_at=expires_at,
                notes=notes,
            )
            log_event(
                actor=actor,
                action="CREATE",
                entity="Booking",
                object_id=booking.pk,
                changes={
                    "court": locked_court.pk,
                    "member": member.pk,
                    "start_at": start_at.isoformat(),
                    "end_at": end_at.isoformat(),
                },
            )
            return booking
    except IntegrityError as exc:
        raise ValidationError("La pista ya tiene una reserva en esa franja.") from exc


def update_booking(*, booking, member, court, start_at, end_at, actor, notes=""):
    config = ClubConfig.get_solo()
    if booking.status not in ACTIVE_STATUSES:
        raise ValidationError("Solo se pueden modificar reservas pendientes o confirmadas.")
    _validate_base(member, court)
    _validate_times(config, start_at, end_at)

    try:
        with transaction.atomic():
            locked = Booking.objects.select_for_update().get(pk=booking.pk)
            if locked.status not in ACTIVE_STATUSES:
                raise ValidationError("La reserva ya no se puede modificar.")
            locked_court = Court.all_objects.select_for_update().get(pk=court.pk)
            if not locked_court.is_active:
                raise ValidationError("La pista no está activa.")
            _check_overlap(locked_court, start_at, end_at, exclude_pk=locked.pk)

            locked.member = member
            locked.court = locked_court
            locked.start_at = start_at
            locked.end_at = end_at
            locked.notes = notes
            if locked.status == Booking.Status.PENDING:
                locked.expires_at = timezone.now() + timedelta(minutes=config.confirmation_minutes)
            locked.save()
            log_event(
                actor=actor,
                action="UPDATE",
                entity="Booking",
                object_id=locked.pk,
                changes={
                    "court": locked_court.pk,
                    "member": member.pk,
                    "start_at": start_at.isoformat(),
                    "end_at": end_at.isoformat(),
                },
            )
            return locked
    except IntegrityError as exc:
        raise ValidationError("La pista ya tiene una reserva en esa franja.") from exc


def confirm_booking(booking, actor):
    with transaction.atomic():
        locked = Booking.objects.select_for_update().get(pk=booking.pk)
        if locked.status != Booking.Status.PENDING:
            raise ValidationError("Solo se pueden confirmar reservas pendientes.")
        locked.status = Booking.Status.CONFIRMED
        locked.confirmed_at = timezone.now()
        locked.expires_at = None
        locked.save(update_fields=["status", "confirmed_at", "expires_at"])
        log_event(actor=actor, action="CONFIRM", entity="Booking", object_id=locked.pk, changes={"status": "CONFIRMED"})
        return locked


def cancel_booking(booking, actor, reason=""):
    with transaction.atomic():
        locked = Booking.objects.select_for_update().get(pk=booking.pk)
        if locked.status not in ACTIVE_STATUSES:
            raise ValidationError("La reserva ya no se puede cancelar.")
        locked.status = Booking.Status.CANCELLED
        locked.cancelled_at = timezone.now()
        locked.cancel_reason = reason
        locked.save(update_fields=["status", "cancelled_at", "cancel_reason"])
        log_event(
            actor=actor,
            action="CANCEL",
            entity="Booking",
            object_id=locked.pk,
            changes={"status": "CANCELLED", "reason": reason},
        )
        return locked
