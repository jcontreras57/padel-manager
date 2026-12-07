from django.conf import settings
from django.db import models
from django.utils import timezone


class ActiveMemberManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(is_active=True)


class Member(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="member_profile",
        verbose_name="usuario",
    )
    member_number = models.CharField("número de socio", max_length=20, unique=True)
    first_name = models.CharField("nombre", max_length=80)
    last_name = models.CharField("apellidos", max_length=120)
    dni = models.CharField("DNI", max_length=20, unique=True)
    email = models.EmailField("correo", blank=True)
    phone = models.CharField("teléfono", max_length=30)
    address = models.CharField("dirección", max_length=200, blank=True)
    city = models.CharField("ciudad", max_length=80, blank=True)
    postal_code = models.CharField("código postal", max_length=10, blank=True)
    birth_date = models.DateField("fecha de nacimiento", null=True, blank=True)
    join_date = models.DateField("fecha de alta", default=timezone.localdate)
    is_active = models.BooleanField("activo", default=True)
    deactivated_at = models.DateTimeField("fecha de baja", null=True, blank=True)
    notes = models.TextField("notas", blank=True)
    created_at = models.DateTimeField("creado", auto_now_add=True)
    updated_at = models.DateTimeField("actualizado", auto_now=True)

    objects = ActiveMemberManager()
    all_objects = models.Manager()

    class Meta:
        ordering = ["last_name", "first_name"]
        verbose_name = "socio"
        verbose_name_plural = "socios"

    def __str__(self):
        return f"{self.last_name}, {self.first_name} ({self.member_number})"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    def deactivate(self):
        self.is_active = False
        self.deactivated_at = timezone.now()
        self.save(update_fields=["is_active", "deactivated_at", "updated_at"])

    def activate(self):
        self.is_active = True
        self.deactivated_at = None
        self.save(update_fields=["is_active", "deactivated_at", "updated_at"])
