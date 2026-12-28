from datetime import datetime, time, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.bookings.models import Booking
from apps.core.models import ClubConfig
from apps.courts.models import Court
from apps.members.models import Member

from .forms import OccupancyFilterForm, ReportFilterForm
from .selectors import occupancy_report, reservation_rows, reservation_summary


def aware(day, hour, minute=0):
    return timezone.make_aware(datetime.combine(day, time(hour, minute)), timezone.get_current_timezone())


class ReportSelectorTests(TestCase):
    def setUp(self):
        self.member = Member.objects.create(
            member_number="SOC-201", first_name="Ana", last_name="Torres", dni="11111111A",
            phone="600 111 111",
        )
        self.court1 = Court.objects.create(name="Pista 1", court_type="INDOOR")
        self.court2 = Court.objects.create(name="Pista 2", court_type="OUTDOOR")
        config = ClubConfig.get_solo()
        config.opening_time = time(8, 0)
        config.closing_time = time(22, 0)
        config.save()
        self.day = timezone.localdate()

    def make_booking(self, court, hour, status=Booking.Status.CONFIRMED, minutes=90, day=None):
        day = day or self.day
        start = aware(day, hour)
        return Booking.objects.create(
            member=self.member,
            court=court,
            start_at=start,
            end_at=start + timedelta(minutes=minutes),
            status=status,
            expires_at=aware(day, hour) + timedelta(minutes=15) if status == Booking.Status.PENDING else None,
        )

    def test_reservation_rows_filter_by_range_court_and_status(self):
        a = self.make_booking(self.court1, 9, Booking.Status.CONFIRMED)
        b = self.make_booking(self.court2, 10, Booking.Status.PENDING)
        self.make_booking(self.court1, 11, Booking.Status.CONFIRMED, day=self.day + timedelta(days=3))

        self.assertEqual(reservation_rows(self.day, self.day).count(), 2)
        self.assertEqual(reservation_rows(self.day, self.day, court_id=self.court1.pk).count(), 1)
        self.assertEqual(
            reservation_rows(self.day, self.day, status=Booking.Status.PENDING).get().pk, b.pk
        )
        self.assertEqual(
            reservation_rows(self.day, self.day, court_id=self.court2.pk, status=Booking.Status.CONFIRMED).count(),
            0,
        )
        self.assertEqual(reservation_rows(self.day, self.day, court_id=self.court1.pk).get().pk, a.pk)

    def test_reservation_summary_groups_by_status(self):
        self.make_booking(self.court1, 9, Booking.Status.CONFIRMED)
        self.make_booking(self.court2, 9, Booking.Status.CONFIRMED)
        self.make_booking(self.court1, 11, Booking.Status.CANCELLED)
        summary = {item["status"]: item for item in reservation_summary(reservation_rows(self.day, self.day))}
        self.assertEqual(summary["CONFIRMED"]["total"], 2)
        self.assertEqual(summary["CANCELLED"]["total"], 1)
        self.assertEqual(summary["CONFIRMED"]["label"], "Confirmada")

    def test_occupancy_counts_only_confirmed_bookings(self):
        self.make_booking(self.court1, 9, Booking.Status.CONFIRMED, minutes=90)
        self.make_booking(self.court1, 12, Booking.Status.PENDING, minutes=90)
        self.make_booking(self.court1, 15, Booking.Status.CANCELLED, minutes=90)
        self.make_booking(self.court2, 9, Booking.Status.CONFIRMED, minutes=60)

        report = occupancy_report(self.day, self.day)
        rows = {row["court"].pk: row for row in report["rows"]}

        self.assertEqual(rows[self.court1.pk]["bookings"], 1)
        self.assertEqual(rows[self.court1.pk]["occupied_minutes"], 90)
        self.assertEqual(rows[self.court1.pk]["available_minutes"], 840)
        self.assertEqual(rows[self.court1.pk]["occupancy"], 10.7)
        self.assertEqual(rows[self.court2.pk]["occupied_minutes"], 60)
        self.assertEqual(rows[self.court2.pk]["occupancy"], 7.1)
        self.assertEqual(report["total_occupied"], 150)
        self.assertEqual(report["total_available"], 1680)
        self.assertEqual(report["total_occupancy"], 8.9)
        self.assertEqual(report["days"], 1)
        self.assertEqual(report["daily_minutes"], 840)

    def test_occupancy_ignores_expired_and_supports_filters(self):
        booking = self.make_booking(self.court1, 9, Booking.Status.PENDING)
        booking.status = Booking.Status.EXPIRED
        booking.expires_at = None
        booking.expired_at = timezone.now()
        booking.save()
        self.make_booking(self.court1, 11, Booking.Status.CONFIRMED, minutes=90)
        self.make_booking(self.court2, 9, Booking.Status.CONFIRMED, minutes=90)

        report = occupancy_report(self.day, self.day, court_id=self.court1.pk)
        self.assertEqual(len(report["rows"]), 1)
        self.assertEqual(report["rows"][0]["court"].pk, self.court1.pk)
        self.assertEqual(report["total_available"], 840)
        self.assertEqual(report["total_occupancy"], 10.7)

    def test_occupancy_spans_multiple_days_inclusive(self):
        self.make_booking(self.court1, 9, Booking.Status.CONFIRMED, day=self.day)
        self.make_booking(self.court1, 9, Booking.Status.CONFIRMED, day=self.day + timedelta(days=1))
        report = occupancy_report(self.day, self.day + timedelta(days=1), court_id=self.court1.pk)
        self.assertEqual(report["days"], 2)
        self.assertEqual(report["rows"][0]["available_minutes"], 1680)
        self.assertEqual(report["rows"][0]["occupied_minutes"], 180)
        self.assertEqual(report["rows"][0]["occupancy"], 10.7)

    def test_occupancy_without_courts_returns_zero(self):
        Court.objects.all().delete()
        report = occupancy_report(self.day, self.day)
        self.assertEqual(report["rows"], [])
        self.assertEqual(report["total_occupancy"], 0)

    def test_filter_forms_validate_date_order(self):
        form = ReportFilterForm({"date_from": "2026-12-10", "date_to": "2026-12-01"})
        self.assertFalse(form.is_valid())
        self.assertIn("no puede ser posterior", str(form.errors))
        form = OccupancyFilterForm({"date_from": "2026-12-01", "date_to": "2026-12-10"})
        self.assertTrue(form.is_valid())


class ReportViewTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.admin = User.objects.create_user(
            username="admin_rep", email="admin_rep@test.com", password="pass1234", role="ADMIN"
        )
        self.staff = User.objects.create_user(
            username="staff_rep", email="staff_rep@test.com", password="pass1234", role="STAFF"
        )
        self.member_user = User.objects.create_user(
            username="member_rep", email="member_rep@test.com", password="pass1234", role="MEMBER"
        )
        self.coach_user = User.objects.create_user(
            username="coach_rep", email="coach_rep@test.com", password="pass1234", role="COACH"
        )
        self.member = Member.objects.create(
            member_number="SOC-301", first_name="Ana", last_name="Torres", dni="11111111A",
            phone="600 111 111",
        )
        self.court1 = Court.objects.create(name="Pista Central", court_type="INDOOR")
        self.court2 = Court.objects.create(name="Pista Exterior", court_type="OUTDOOR")
        ClubConfig.get_solo()
        self.day = timezone.localdate()
        self.booking = Booking.objects.create(
            member=self.member,
            court=self.court1,
            start_at=aware(self.day, 10),
            end_at=aware(self.day, 11, 30),
            status=Booking.Status.CONFIRMED,
        )

    def test_anonymous_user_is_redirected_to_login(self):
        for name in ("report_reservations", "report_occupancy"):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 302)
            self.assertIn("/login/", response.url)

    def test_member_and_coach_cannot_access_reports(self):
        for user in (self.member_user, self.coach_user):
            self.client.force_login(user)
            for name in ("report_reservations", "report_occupancy"):
                self.assertEqual(self.client.get(reverse(name)).status_code, 403)

    def test_admin_and_staff_can_access_reports(self):
        for user in (self.admin, self.staff):
            self.client.force_login(user)
            for name in ("report_reservations", "report_occupancy"):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)

    def test_reservation_report_shows_summary_and_filters(self):
        self.client.force_login(self.admin)
        url = reverse("report_reservations")
        response = self.client.get(url, {"date_from": self.day, "date_to": self.day})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Pista Central")
        self.assertContains(response, "Confirmada")
        self.assertEqual(response.context["total_count"], 1)

        response = self.client.get(
            url, {"date_from": self.day, "date_to": self.day, "court": self.court2.pk}
        )
        self.assertEqual(response.context["total_count"], 0)
        self.assertEqual(response.context["bookings"].count(), 0)
        self.assertContains(response, "No hay reservas con esos filtros.")

        response = self.client.get(
            url, {"date_from": self.day, "date_to": self.day, "status": Booking.Status.CANCELLED}
        )
        self.assertEqual(response.context["total_count"], 0)

        response = self.client.get(
            url, {"date_from": self.day, "date_to": self.day, "court": self.court1.pk,
                  "status": Booking.Status.CONFIRMED}
        )
        self.assertEqual(response.context["total_count"], 1)

    def test_reservation_report_shows_error_for_invalid_range(self):
        self.client.force_login(self.admin)
        response = self.client.get(
            reverse("report_reservations"),
            {"date_from": "2026-12-10", "date_to": "2026-12-01"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "no puede ser posterior")

    def test_occupancy_report_shows_indicator_and_filters(self):
        self.client.force_login(self.admin)
        url = reverse("report_occupancy")
        response = self.client.get(url, {"date_from": self.day, "date_to": self.day})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Indicador de ocupación")
        self.assertContains(response, "Pista Central")
        self.assertContains(response, "Pista Exterior")
        report = response.context["report"]
        self.assertEqual(report["days"], 1)
        self.assertEqual(report["rows"][0]["occupied_minutes"], 90)

        response = self.client.get(
            url, {"date_from": self.day, "date_to": self.day, "court": self.court2.pk}
        )
        self.assertEqual(len(response.context["report"]["rows"]), 1)
        self.assertEqual(response.context["report"]["rows"][0]["court"].pk, self.court2.pk)
