from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    class Result(models.TextChoices):
        OK = "OK", "OK"
        ERROR = "ERROR", "Error"

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
        verbose_name="usuario",
    )
    action = models.CharField("acción", max_length=40)
    entity = models.CharField("entidad", max_length=40)
    object_id = models.CharField("identificador", max_length=64)
    changes = models.JSONField("cambios", default=dict, blank=True)
    result = models.CharField("resultado", max_length=10, choices=Result.choices, default=Result.OK)
    ip_address = models.GenericIPAddressField("IP", null=True, blank=True)
    created_at = models.DateTimeField("fecha", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "registro de auditoría"
        verbose_name_plural = "registros de auditoría"
        indexes = [
            models.Index(fields=["entity", "object_id"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return f"{self.created_at:%d/%m/%Y %H:%M} · {self.action} · {self.entity} #{self.object_id}"
