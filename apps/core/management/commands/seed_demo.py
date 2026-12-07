from datetime import date

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from apps.audit.models import AuditLog
from apps.courts.models import Court
from apps.members.models import Member


class Command(BaseCommand):
    help = "Crea usuarios, socios y pistas de demostración para el prototipo."

    def handle(self, *args, **options):
        User = get_user_model()

        demo_users = [
            ("admin", "admin1234", "ADMIN", "Admin", "PadelClub", True, True),
            ("staff", "staff1234", "STAFF", "Laura", "Recepción", False, False),
            ("socio", "socio1234", "MEMBER", "Ana", "Torres", False, False),
            ("coach", "coach1234", "COACH", "Pablo", "Romero", False, False),
        ]

        users = {}
        for username, password, role, first_name, last_name, is_staff, is_superuser in demo_users:
            user, _ = User.objects.get_or_create(username=username)
            user.email = f"{username}@padelclub.test"
            user.first_name = first_name
            user.last_name = last_name
            user.role = role
            user.is_staff = is_staff
            user.is_superuser = is_superuser
            user.is_active = True
            user.set_password(password)
            user.save()
            users[username] = user

        demo_members = [
            ("SOC-001", "Ana", "Torres", "11111111A", "600 112 233", "ana.torres@example.com", True, users["socio"]),
            ("SOC-002", "Luis", "Martín", "22222222B", "600 223 344", "luis.martin@example.com", True, None),
            ("SOC-003", "Marta", "Ruiz", "33333333C", "600 334 455", "marta.ruiz@example.com", True, None),
            ("SOC-004", "Carlos", "Vidal", "44444444D", "600 445 566", "carlos.vidal@example.com", True, None),
            ("SOC-005", "Elena", "Sanz", "55555555E", "600 556 677", "elena.sanz@example.com", False, None),
        ]

        for number, first_name, last_name, dni, phone, email, is_active, user in demo_members:
            member, created = Member.all_objects.get_or_create(
                member_number=number,
                defaults={
                    "first_name": first_name,
                    "last_name": last_name,
                    "dni": dni,
                    "phone": phone,
                    "email": email,
                    "join_date": date(2025, 1, 12),
                    "is_active": is_active,
                    "user": user,
                },
            )
            if not created and user and member.user_id != user.id:
                member.user = user
                member.save(update_fields=["user"])

        demo_courts = [
            ("Pista 1", "INDOOR", "Césped sintético", True),
            ("Pista 2", "INDOOR", "Césped sintético", True),
            ("Pista 3", "PANORAMIC", "Césped sintético", True),
            ("Pista 4", "OUTDOOR", "Cemento", True),
            ("Pista 5", "OUTDOOR", "Cemento", True),
            ("Pista 6", "INDOOR", "Césped sintético", False),
        ]

        for name, court_type, surface, is_active in demo_courts:
            Court.all_objects.get_or_create(
                name=name,
                defaults={
                    "court_type": court_type,
                    "surface": surface,
                    "is_active": is_active,
                },
            )

        if not AuditLog.objects.exists():
            AuditLog.objects.create(
                actor=users["admin"],
                action="CREATE",
                entity="Demo",
                object_id="seed",
                changes={"usuarios": 4, "socios": len(demo_members), "pistas": len(demo_courts)},
            )

        self.stdout.write(self.style.SUCCESS("Datos de demostración creados."))
        self.stdout.write("Usuarios: admin/admin1234 · staff/staff1234 · socio/socio1234 · coach/coach1234")
