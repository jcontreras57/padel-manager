from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Administrador"
        STAFF = "STAFF", "Personal"
        MEMBER = "MEMBER", "Socio"
        COACH = "COACH", "Entrenador"

    role = models.CharField("rol", max_length=10, choices=Role.choices, default=Role.MEMBER)
    email = models.EmailField("correo electrónico", unique=True)

    def __str__(self):
        return self.get_full_name() or self.username

    @property
    def is_admin_role(self):
        return self.is_superuser or self.role == self.Role.ADMIN

    @property
    def can_manage(self):
        return self.is_superuser or self.role in {self.Role.ADMIN, self.Role.STAFF}

    @property
    def role_label(self):
        return self.get_role_display()
