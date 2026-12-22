import threading
from datetime import datetime, time, timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import connections
from django.test import TestCase, TransactionTestCase
from django.urls import reverse
from django.utils import timezone

from apps.audit.models import AuditLog
from apps.core.models import ClubConfig
from apps.courts.models import Court
from apps.members.models import Member

from .models import Booking
from .selectors import get_availability
from .services import cancel_booking, confirm_booking, create_booking, update_booking


def aware(day, hour, minute=0):
    return timezone.make_aware(datetime.combine(day, time(hour, minute)), timezone.get_current_timezone())


class BookingServiceTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.admin = User.objects.create_user(
            username="admin_booking", email="admin_booking@test.com", password="pass1234", role="ADMIN"
        )
        self.member_user = User.objects.create_user(
            username="member_booking", email="member_booking@test.com", password="pass1234", role="MEMBER"
        )
        self.coach_user = User.objects.create_user(
            username="coach_booking", email="coach_booking@test.com", password="pass1234", role="COACH"
        )
        self.member = Member.objects.create(
            member_number="SOC-001", first_name="Ana", last_name="Torres", dni="11111111A",
            phone="600 111 111", user=self.member_user,
        )
        self.other_member = Member.objects.create(
            member_number="SOC-002", first_name="Luis", last_name="Martín", dni="22222222B",
            phone="600 222 222",
        )
        self.court = Court.objects.create(name="Pista 1", court_type="INDOOR")
        self.court2 = Court.objects.create(name="Pista 2", court_type="INDOOR")
        ClubConfig.get_solo()
        self.day = timezone.localdate() + timedelta(days=1)
        self.start = aware(self.day, 18)
        self.end = aware(self.day, 19, 30)

    def test_create_booking_sets_pending_and_expiry(self):
        booking = create_booking(
            member=self.member, court=self.court, start_at=self.start, end_at=self.end, actor=self.admin
        )
        self.assertEqual(booking.status, Booking.Status.PENDING)
        self.assertIsNotNone(booking.expires_at)
        self.assertEqual(Booking.objects.count(), 1)
        self.assertTrue(AuditLog.objects.filter(action="CREATE", entity="Booking").exists())

    def test_overlapping_booking_is_rejected(self):
        create_booking(member=self.member, court=self.court, start_at=self.start, end_at=self.end, actor=self.admin)
        with self.assertRaises(ValidationError):
            create_booking(
                member=self.other_member, court=self.court,
                start_at=aware(self.day, 19), end_at=aware(self.day, 20), actor=self.admin,
            )
        self.assertEqual(Booking.objects.count(), 1)

    def test_consecutive_booking_is_allowed(self):
        create_booking(member=self.member, court=self.court, start_at=self.start, end_at=self.end, actor=self.admin)
        second = create_booking(
            member=self.other_member, court=self.court,
            start_at=self.end, end_at=aware(self.day, 21), actor=self.admin,
        )
        self.assertEqual(Booking.objects.count(), 2)
        self.assertEqual(second.status, Booking.Status.PENDING)

    def test_same_slot_on_another_court_is_allowed(self):
        create_booking(member=self.member, court=self.court, start_at=self.start, end_at=self.end, actor=self.admin)
        create_booking(member=self.other_member, court=self.court2, start_at=self.start, end_at=self.end, actor=self.admin)
        self.assertEqual(Booking.objects.count(), 2)

    def test_update_booking_rejects_overlap_and_allows_free_slot(self):
        first = create_booking(member=self.member, court=self.court, start_at=self.start, end_at=self.end, actor=self.admin)
        create_booking(member=self.other_member, court=self.court2, start_at=self.start, end_at=self.end, actor=self.admin)
        with self.assertRaises(ValidationError):
            update_booking(
                booking=first, member=self.member, court=self.court2,
                start_at=self.start, end_at=self.end, actor=self.admin,
            )
        updated = update_booking(
            booking=first, member=self.member, court=self.court,
            start_at=aware(self.day, 20), end_at=aware(self.day, 21, 30), actor=self.admin,
        )
        self.assertEqual(timezone.localtime(updated.start_at).hour, 20)

    def test_cancel_and_confirm(self):
        booking = create_booking(member=self.member, court=self.court, start_at=self.start, end_at=self.end, actor=self.admin)
        confirm_booking(booking, self.admin)
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.CONFIRMED)
        self.assertIsNone(booking.expires_at)
        cancel_booking(booking, self.admin, reason="Prueba")
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.CANCELLED)
        self.assertEqual(booking.cancel_reason, "Prueba")

    def test_availability_marks_booked_slot(self):
        create_booking(member=self.member, court=self.court, start_at=self.start, end_at=self.end, actor=self.admin)
        availability, _ = get_availability(self.day, self.court.pk)
        self.assertEqual(len(availability), 1)
        slot = next(s for s in availability[0]["slots"] if s["start"] <= self.start < s["end"])
        self.assertEqual(slot["status"], "pending")

    def test_member_only_sees_own_bookings(self):
        own = create_booking(member=self.member, court=self.court, start_at=self.start, end_at=self.end, actor=self.member_user)
        other = create_booking(
            member=self.other_member, court=self.court2, start_at=self.start, end_at=self.end, actor=self.admin
        )
        self.client.force_login(self.member_user)
        response = self.client.get(reverse("booking_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.member.member_number, count=0)
        self.assertContains(response, self.member.full_name)
        self.assertNotContains(response, self.other_member.full_name)

        self.assertEqual(self.client.get(reverse("booking_detail", args=[own.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse("booking_detail", args=[other.pk])).status_code, 403)

    def test_member_cannot_see_other_booking(self):
        other = create_booking(
            member=self.other_member, court=self.court, start_at=self.start, end_at=self.end, actor=self.admin
        )
        self.client.force_login(self.member_user)
        self.assertEqual(self.client.get(reverse("booking_detail", args=[other.pk])).status_code, 403)

    def test_member_cannot_create_for_another_member(self):
        self.client.force_login(self.member_user)
        response = self.client.post(
            reverse("booking_create"),
            {
                "member": self.other_member.pk,
                "court": self.court.pk,
                "date": self.day.isoformat(),
                "start_time": "18:00",
                "end_time": "19:30",
                "notes": "",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Booking.objects.count(), 0)

    def test_member_can_create_own_booking(self):
        self.client.force_login(self.member_user)
        response = self.client.post(
            reverse("booking_create"),
            {
                "member": self.member.pk,
                "court": self.court.pk,
                "date": self.day.isoformat(),
                "start_time": "18:00",
                "end_time": "19:30",
                "notes": "",
            },
        )
        self.assertEqual(response.status_code, 302)
        booking = Booking.objects.get()
        self.assertEqual(booking.member, self.member)

    def test_coach_cannot_open_booking_list(self):
        self.client.force_login(self.coach_user)
        self.assertEqual(self.client.get(reverse("booking_list")).status_code, 403)

    def test_availability_page_is_public_for_logged_users(self):
        self.client.force_login(self.member_user)
        response = self.client.get(reverse("availability"), {"date": self.day.isoformat()})
        self.assertEqual(response.status_code, 200)


class BookingConcurrencyTests(TransactionTestCase):
    def setUp(self):
        User = get_user_model()
        self.admin = User.objects.create_user(
            username="admin_concurrency", email="admin_concurrency@test.com", password="pass1234", role="ADMIN"
        )
        self.member = Member.objects.create(
            member_number="SOC-C1", first_name="Ana", last_name="Torres", dni="33333333C", phone="600 333 333"
        )
        self.member2 = Member.objects.create(
            member_number="SOC-C2", first_name="Luis", last_name="Martín", dni="44444444D", phone="600 444 444"
        )
        self.court = Court.objects.create(name="Pista C", court_type="INDOOR")
        ClubConfig.get_solo()
        self.day = timezone.localdate() + timedelta(days=1)
        self.start = aware(self.day, 18)
        self.end = aware(self.day, 19, 30)

    def test_simultaneous_bookings_only_one_succeeds(self):
        barrier = threading.Barrier(2)
        results = []

        def worker(member):
            try:
                connections.close_all()
                barrier.wait(timeout=10)
                create_booking(
                    member=member, court=self.court,
                    start_at=self.start, end_at=self.end, actor=self.admin,
                )
                results.append("ok")
            except Exception as exc:
                results.append(type(exc).__name__)
            finally:
                connections.close_all()

        threads = [threading.Thread(target=worker, args=(m,)) for m in (self.member, self.member2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=20)

        self.assertEqual(Booking.objects.count(), 1)
        self.assertEqual(results.count("ok"), 1)
