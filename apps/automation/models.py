from django.db import models


class ProcessRun(models.Model):
    class Status(models.TextChoices):
        RUNNING = "RUNNING", "En ejecución"
        OK = "OK", "Correcto"
        ERROR = "ERROR", "Error"

    process_name = models.CharField("proceso", max_length=80, default="expire_pending_bookings")
    started_at = models.DateTimeField("inicio", auto_now_add=True)
    finished_at = models.DateTimeField("fin", null=True, blank=True)
    status = models.CharField("estado", max_length=10, choices=Status.choices, default=Status.RUNNING)
    processed_count = models.PositiveIntegerField("reservas procesadas", default=0)
    error_message = models.TextField("error", blank=True)

    class Meta:
        ordering = ["-started_at"]
        verbose_name = "ejecución de proceso"
        verbose_name_plural = "ejecuciones de procesos"

    def __str__(self):
        return f"{self.process_name} · {self.started_at:%d/%m/%Y %H:%M} · {self.get_status_display()}"
