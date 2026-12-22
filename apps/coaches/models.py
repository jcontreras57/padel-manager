from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone


class ActiveCoachManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(is_active=True)


class Coach(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="coach_profile",
        verbose_name="usuario",
    )
    first_name = models.CharField("nombre", max_length=80)
    last_name = models.CharField("apellidos", max_length=120)
    dni = models.CharField("DNI", max_length=20, unique=True)
    email = models.EmailField("correo", blank=True)
    phone = models.CharField("teléfono", max_length=30)
    license_number = models.CharField("titulación", max_length=40, blank=True)
    specialty = models.CharField("especialidad", max_length=120, blank=True)
    is_active = models.BooleanField("activo", default=True)
    deactivated_at = models.DateTimeField("fecha de baja", null=True, blank=True)
    notes = models.TextField("notas", blank=True)
    created_at = models.DateTimeField("creado", auto_now_add=True)
    updated_at = models.DateTimeField("actualizado", auto_now=True)

    objects = ActiveCoachManager()
    all_objects = models.Manager()

    class Meta:
        ordering = ["last_name", "first_name"]
        verbose_name = "entrenador"
        verbose_name_plural = "entrenadores"

    def __str__(self):
        return f"{self.last_name}, {self.first_name}"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def availability_summary(self):
        rows = list(self.availabilities.all())
        if not rows:
            return "Sin disponibilidad"
        parts = [f"{row.get_weekday_display()} {row.start_time:%H:%M}-{row.end_time:%H:%M}" for row in rows[:3]]
        if len(rows) > 3:
            parts.append("…")
        return "; ".join(parts)

    def deactivate(self):
        self.is_active = False
        self.deactivated_at = timezone.now()
        self.save(update_fields=["is_active", "deactivated_at", "updated_at"])

    def activate(self):
        self.is_active = True
        self.deactivated_at = None
        self.save(update_fields=["is_active", "deactivated_at", "updated_at"])


class CoachAvailability(models.Model):
    class Weekday(models.IntegerChoices):
        MONDAY = 0, "Lunes"
        TUESDAY = 1, "Martes"
        WEDNESDAY = 2, "Miércoles"
        THURSDAY = 3, "Jueves"
        FRIDAY = 4, "Viernes"
        SATURDAY = 5, "Sábado"
        SUNDAY = 6, "Domingo"

    coach = models.ForeignKey(Coach, on_delete=models.CASCADE, related_name="availabilities", verbose_name="entrenador")
    weekday = models.PositiveSmallIntegerField("día", choices=Weekday.choices)
    start_time = models.TimeField("inicio")
    end_time = models.TimeField("fin")

    class Meta:
        ordering = ["weekday", "start_time"]
        verbose_name = "disponibilidad"
        verbose_name_plural = "disponibilidades"
        constraints = [
            models.UniqueConstraint(
                fields=["coach", "weekday", "start_time", "end_time"],
                name="coach_availability_unique",
            ),
            models.CheckConstraint(
                condition=Q(start_time__lt=models.F("end_time")),
                name="coach_availability_start_before_end",
            ),
            models.CheckConstraint(
                condition=Q(weekday__gte=0) & Q(weekday__lte=6),
                name="coach_availability_weekday_range",
            ),
        ]

    def __str__(self):
        return f"{self.coach} · {self.get_weekday_display()} {self.start_time:%H:%M}-{self.end_time:%H:%M}"
