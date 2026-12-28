from django.conf import settings
from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import DateTimeRangeField, RangeOperators
from django.db import models
from django.db.models import F, Func, Q


class TsTzRange(Func):
    function = "TSTZRANGE"
    output_field = DateTimeRangeField()
    arity = 2


class Booking(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pendiente"
        CONFIRMED = "CONFIRMED", "Confirmada"
        CANCELLED = "CANCELLED", "Cancelada"
        EXPIRED = "EXPIRED", "Caducada"

    member = models.ForeignKey(
        "members.Member",
        on_delete=models.PROTECT,
        related_name="bookings",
        verbose_name="socio",
    )
    court = models.ForeignKey(
        "courts.Court",
        on_delete=models.PROTECT,
        related_name="bookings",
        verbose_name="pista",
    )
    start_at = models.DateTimeField("inicio")
    end_at = models.DateTimeField("fin")
    status = models.CharField("estado", max_length=10, choices=Status.choices, default=Status.PENDING)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_bookings",
        verbose_name="creada por",
    )
    created_at = models.DateTimeField("creada", auto_now_add=True)
    expires_at = models.DateTimeField("caduca", null=True, blank=True)
    confirmed_at = models.DateTimeField("confirmada", null=True, blank=True)
    cancelled_at = models.DateTimeField("cancelada", null=True, blank=True)
    expired_at = models.DateTimeField("caducada", null=True, blank=True)
    cancel_reason = models.CharField("motivo de cancelación", max_length=200, blank=True)
    notes = models.TextField("observaciones", blank=True)

    class Meta:
        ordering = ["start_at"]
        verbose_name = "reserva"
        verbose_name_plural = "reservas"
        indexes = [
            models.Index(fields=["court", "start_at"]),
            models.Index(fields=["status", "expires_at"]),
            models.Index(fields=["member", "start_at"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(end_at__gt=F("start_at")),
                name="booking_end_after_start",
            ),
            models.CheckConstraint(
                condition=Q(status__in=["PENDING", "CONFIRMED", "CANCELLED", "EXPIRED"]),
                name="booking_status_valid",
            ),
            models.CheckConstraint(
                condition=(Q(status="PENDING") & Q(expires_at__isnull=False)) | ~Q(status="PENDING"),
                name="booking_pending_has_expiry",
            ),
            ExclusionConstraint(
                name="booking_no_overlap",
                expressions=[
                    ("court", RangeOperators.EQUAL),
                    (TsTzRange("start_at", "end_at"), RangeOperators.OVERLAPS),
                ],
                condition=Q(status__in=["PENDING", "CONFIRMED"]),
            ),
        ]

    def __str__(self):
        return f"{self.court} · {self.start_at:%d/%m/%Y %H:%M} · {self.get_status_display()}"

    @property
    def is_active(self):
        return self.status in {self.Status.PENDING, self.Status.CONFIRMED}
