from django.db import models
from django.utils import timezone


class ActiveCourtManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(is_active=True)


class Court(models.Model):
    class CourtType(models.TextChoices):
        INDOOR = "INDOOR", "Indoor"
        OUTDOOR = "OUTDOOR", "Exterior"
        PANORAMIC = "PANORAMIC", "Panorámica"

    name = models.CharField("nombre", max_length=80, unique=True)
    court_type = models.CharField("tipo", max_length=20, choices=CourtType.choices, default=CourtType.INDOOR)
    surface = models.CharField("superficie", max_length=40, blank=True)
    is_active = models.BooleanField("activa", default=True)
    deactivated_at = models.DateTimeField("fecha de baja", null=True, blank=True)
    observations = models.TextField("observaciones", blank=True)
    created_at = models.DateTimeField("creada", auto_now_add=True)
    updated_at = models.DateTimeField("actualizada", auto_now=True)

    objects = ActiveCourtManager()
    all_objects = models.Manager()

    class Meta:
        ordering = ["name"]
        verbose_name = "pista"
        verbose_name_plural = "pistas"

    def __str__(self):
        return self.name

    def deactivate(self):
        self.is_active = False
        self.deactivated_at = timezone.now()
        self.save(update_fields=["is_active", "deactivated_at", "updated_at"])

    def activate(self):
        self.is_active = True
        self.deactivated_at = None
        self.save(update_fields=["is_active", "deactivated_at", "updated_at"])
