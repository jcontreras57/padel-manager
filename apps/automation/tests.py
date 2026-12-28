from datetime import datetime, time, timedelta
from io import StringIO
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from apps.audit.models import AuditLog
from apps.bookings.models import Booking
from apps.core.models import ClubConfig
from apps.courts.models import Court
from apps.members.models import Member

from .models import ProcessRun
from .services import expire_pending_bookings


def aware(day, hour, minute=0):
    return timezone.make_aware(datetime.combine(day, time(hour, minute)), timezone.get_current_timezone())


class ExpirePendingBookingsTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.admin = User.objects.create_user(
            username="admin_auto", email="admin_auto@test.com", password="pass1234", role="ADMIN"
        )
        self.member = Member.objects.create(
            member_number="SOC-101", first_name="Ana", last_name="Torres", dni="11111111A",
            phone="600 111 111",
        )
        self.court = Court.objects.create(name="Pista 1", court_type="INDOOR")
        self.court2 = Court.objects.create(name="Pista 2", court_type="INDOOR")
        ClubConfig.get_solo()
        self.now = aware(timezone.localdate() + timedelta(days=1), 12)
        self.day = timezone.localdate(self.now) + timedelta(days=1)

    def make_booking(self, court=None, hour=10, status=Booking.Status.PENDING, expires_at=None, minutes=90):
        start = aware(self.day, hour)
        end = start + timedelta(minutes=minutes)
        if status == Booking.Status.PENDING and expires_at is None:
            expires_at = self.now - timedelta(minutes=5)
        return Booking.objects.create(
            member=self.member,
            court=court or self.court,
            start_at=start,
            end_at=end,
            status=status,
            expires_at=expires_at if status == Booking.Status.PENDING else None,
            created_by=self.admin,
        )

    def test_expires_only_pending_past_deadline(self):
        expired = self.make_booking(hour=10, expires_at=self.now - timedelta(minutes=5))
        still_pending = self.make_booking(hour=12, expires_at=self.now + timedelta(minutes=10))
        confirmed = self.make_booking(
            court=self.court2, hour=10, status=Booking.Status.CONFIRMED
        )
        cancelled = self.make_booking(court=self.court, hour=14, status=Booking.Status.CANCELLED)

        run = expire_pending_bookings(now=self.now)

        expired.refresh_from_db()
        still_pending.refresh_from_db()
        confirmed.refresh_from_db()
        cancelled.refresh_from_db()

        self.assertEqual(expired.status, Booking.Status.EXPIRED)
        self.assertEqual(expired.expired_at, self.now)
        self.assertEqual(still_pending.status, Booking.Status.PENDING)
        self.assertIsNone(still_pending.expired_at)
        self.assertEqual(confirmed.status, Booking.Status.CONFIRMED)
        self.assertEqual(cancelled.status, Booking.Status.CANCELLED)
        self.assertEqual(run.status, ProcessRun.Status.OK)
        self.assertEqual(run.processed_count, 1)
        self.assertIsNotNone(run.finished_at)

    def test_exact_deadline_is_expired(self):
        booking = self.make_booking(expires_at=self.now)
        run = expire_pending_bookings(now=self.now)
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.EXPIRED)
        self.assertEqual(run.processed_count, 1)

    def test_idempotent_second_run_does_nothing(self):
        booking = self.make_booking(expires_at=self.now - timedelta(minutes=5))
        first = expire_pending_bookings(now=self.now)
        booking.refresh_from_db()
        expired_at = booking.expired_at
        second = expire_pending_bookings(now=self.now + timedelta(minutes=5))

        booking.refresh_from_db()
        self.assertEqual(first.processed_count, 1)
        self.assertEqual(second.processed_count, 0)
        self.assertEqual(booking.expired_at, expired_at)
        self.assertEqual(AuditLog.objects.filter(action="EXPIRE").count(), 1)
        self.assertEqual(ProcessRun.objects.count(), 2)

    def test_expire_logs_audit_event(self):
        booking = self.make_booking(expires_at=self.now - timedelta(minutes=5))
        expire_pending_bookings(now=self.now)
        log = AuditLog.objects.get(action="EXPIRE")
        self.assertEqual(log.entity, "Booking")
        self.assertEqual(log.object_id, str(booking.pk))
        self.assertIsNone(log.actor)
        self.assertEqual(log.changes["status"], "EXPIRED")

    def test_expired_booking_frees_the_slot(self):
        first = self.make_booking(expires_at=self.now - timedelta(minutes=5), minutes=90)
        expire_pending_bookings(now=self.now)
        replacement = Booking.objects.create(
            member=self.member,
            court=self.court,
            start_at=first.start_at,
            end_at=first.end_at,
            status=Booking.Status.PENDING,
            expires_at=self.now + timedelta(minutes=15),
            created_by=self.admin,
        )
        self.assertEqual(replacement.status, Booking.Status.PENDING)
        self.assertEqual(Booking.objects.filter(status=Booking.Status.EXPIRED).count(), 1)

    def test_no_pending_bookings_records_ok_run(self):
        run = expire_pending_bookings(now=self.now)
        self.assertEqual(run.status, ProcessRun.Status.OK)
        self.assertEqual(run.processed_count, 0)

    def test_run_is_marked_error_on_failure(self):
        self.make_booking(expires_at=self.now - timedelta(minutes=5))
        with mock.patch("apps.automation.services.log_event", side_effect=RuntimeError("fallo")):
            with self.assertRaises(RuntimeError):
                expire_pending_bookings(now=self.now)
        run = ProcessRun.objects.get()
        self.assertEqual(run.status, ProcessRun.Status.ERROR)
        self.assertIn("fallo", run.error_message)

    def test_management_command_outputs_expired_count(self):
        self.make_booking(expires_at=self.now - timedelta(minutes=5))
        out = StringIO()
        with mock.patch("apps.automation.services.timezone.now", return_value=self.now + timedelta(minutes=1)):
            call_command("expire_pending_bookings", stdout=out)
        self.assertIn("1 reservas caducadas", out.getvalue())
        self.assertEqual(Booking.objects.get().status, Booking.Status.EXPIRED)
