from datetime import date, datetime, time, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.audit.models import AuditLog
from apps.bookings.models import Booking
from apps.bookings.services import confirm_booking, create_booking
from apps.coaches.models import Coach, CoachAvailability
from apps.core.models import ClubConfig
from apps.courts.models import Court
from apps.members.models import Member


class Command(BaseCommand):
    help = "Crea usuarios, socios, pistas, entrenadores y reservas de demostración."

    def handle(self, *args, **options):
        User = get_user_model()
        ClubConfig.get_solo()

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

        demo_coaches = [
            ("Pablo", "Romero", "66666666F", "600 111 222", "Nivel II", "Iniciación y técnica", users["coach"], [(0, "09:00", "14:00"), (1, "09:00", "14:00"), (2, "09:00", "14:00"), (3, "09:00", "14:00"), (4, "09:00", "14:00")]),
            ("Nuria", "Gil", "77777777G", "600 333 444", "Nivel III", "Competición", None, [(0, "17:00", "21:00"), (1, "17:00", "21:00"), (2, "17:00", "21:00"), (3, "17:00", "21:00"), (4, "17:00", "21:00")]),
            ("Sergio", "Campos", "88888888H", "600 555 666", "Nivel I", "Escuela infantil", None, [(5, "10:00", "13:00"), (6, "10:00", "13:00")]),
        ]

        for first_name, last_name, dni, phone, license_number, specialty, user, availability in demo_coaches:
            coach, created = Coach.all_objects.get_or_create(
                dni=dni,
                defaults={
                    "first_name": first_name,
                    "last_name": last_name,
                    "phone": phone,
                    "license_number": license_number,
                    "specialty": specialty,
                    "user": user,
                    "email": f"{first_name.lower()}@padelclub.test",
                },
            )
            if not created and user and coach.user_id != user.id:
                coach.user = user
                coach.save(update_fields=["user"])
            for weekday, start, end in availability:
                CoachAvailability.objects.get_or_create(
                    coach=coach,
                    weekday=weekday,
                    start_time=time.fromisoformat(start),
                    end_time=time.fromisoformat(end),
                )

        if not Booking.objects.exists():
            tomorrow = timezone.localdate() + timedelta(days=1)
            tz = timezone.get_current_timezone()
            admin = users["admin"]

            first = create_booking(
                member=Member.objects.get(member_number="SOC-001"),
                court=Court.objects.get(name="Pista 1"),
                start_at=timezone.make_aware(datetime.combine(tomorrow, time(18, 0)), tz),
                end_at=timezone.make_aware(datetime.combine(tomorrow, time(19, 30)), tz),
                actor=admin,
            )
            confirm_booking(first, admin)

            create_booking(
                member=Member.objects.get(member_number="SOC-002"),
                court=Court.objects.get(name="Pista 2"),
                start_at=timezone.make_aware(datetime.combine(tomorrow, time(18, 0)), tz),
                end_at=timezone.make_aware(datetime.combine(tomorrow, time(19, 30)), tz),
                actor=admin,
            )

            third = create_booking(
                member=Member.objects.get(member_number="SOC-003"),
                court=Court.objects.get(name="Pista 1"),
                start_at=timezone.make_aware(datetime.combine(tomorrow, time(19, 30)), tz),
                end_at=timezone.make_aware(datetime.combine(tomorrow, time(21, 0)), tz),
                actor=admin,
            )
            confirm_booking(third, admin)

        if not AuditLog.objects.exists():
            AuditLog.objects.create(
                actor=users["admin"],
                action="CREATE",
                entity="Demo",
                object_id="seed",
                changes={"usuarios": 4, "socios": len(demo_members), "pistas": len(demo_courts), "entrenadores": len(demo_coaches)},
            )

        self.stdout.write(self.style.SUCCESS("Datos de demostración creados."))
        self.stdout.write("Usuarios: admin/admin1234 · staff/staff1234 · socio/socio1234 · coach/coach1234")
