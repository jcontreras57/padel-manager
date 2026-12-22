from datetime import time

from django.core.exceptions import ValidationError
from django.db import models


class ClubConfig(models.Model):
    name = models.CharField("nombre del club", max_length=120, default="PadelClub Valencia")
    legal_name = models.CharField("razón social", max_length=160, blank=True)
    cif = models.CharField("CIF", max_length=20, blank=True)
    address = models.CharField("dirección", max_length=200, default="Calle de la Pista, 12")
    city = models.CharField("ciudad", max_length=80, default="Valencia")
    postal_code = models.CharField("código postal", max_length=10, default="46000")
    phone = models.CharField("teléfono", max_length=30, default="960 000 000")
    email = models.EmailField("correo", default="info@padelclub.test")
    website = models.URLField("web", blank=True)
    opening_time = models.TimeField("apertura", default=time(8, 0))
    closing_time = models.TimeField("cierre", default=time(22, 0))
    slot_minutes = models.PositiveSmallIntegerField("duración de franja (min)", default=90)
    confirmation_minutes = models.PositiveSmallIntegerField("plazo de confirmación (min)", default=15)
    max_advance_days = models.PositiveSmallIntegerField("antelación máxima (días)", default=7)
    timezone = models.CharField("zona horaria", max_length=64, default="Europe/Madrid")
    updated_at = models.DateTimeField("actualizado", auto_now=True)

    class Meta:
        verbose_name = "configuración del club"
        verbose_name_plural = "configuración del club"

    def __str__(self):
        return self.name

    def clean(self):
        if self.opening_time and self.closing_time and self.opening_time >= self.closing_time:
            raise ValidationError({"closing_time": "El cierre debe ser posterior a la apertura."})
        if self.slot_minutes <= 0:
            raise ValidationError({"slot_minutes": "La duración de la franja debe ser mayor que cero."})
        if self.max_advance_days <= 0:
            raise ValidationError({"max_advance_days": "La antelación máxima debe ser mayor que cero."})

    @classmethod
    def get_solo(cls):
        obj = cls.objects.first()
        if obj is None:
            obj = cls.objects.create()
        return obj
