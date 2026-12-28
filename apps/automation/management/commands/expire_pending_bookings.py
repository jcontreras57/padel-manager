from django.core.management.base import BaseCommand

from apps.automation.services import expire_pending_bookings


class Command(BaseCommand):
    help = "Caduca las reservas pendientes cuyo plazo ha vencido y libera sus franjas."

    def handle(self, *args, **options):
        run = expire_pending_bookings()
        self.stdout.write(
            self.style.SUCCESS(
                f"Proceso {run.process_name}: {run.processed_count} reservas caducadas."
            )
        )
