from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.audit.models import AuditLog

from .models import Coach, CoachAvailability


class CoachCrudTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.admin = User.objects.create_user(
            username="admin_coach", email="admin_coach@test.com", password="pass1234", role="ADMIN"
        )
        self.member_user = User.objects.create_user(
            username="member_coach", email="member_coach@test.com", password="pass1234", role="MEMBER"
        )
        self.coach = Coach.objects.create(
            first_name="Nuria", last_name="Gil", dni="77777777G", phone="600 333 444", license_number="Nivel III"
        )
        self.availability = CoachAvailability.objects.create(
            coach=self.coach, weekday=0, start_time="17:00", end_time="21:00"
        )

    def test_create_coach_with_availability(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("coach_create"),
            {
                "first_name": "Pablo",
                "last_name": "Romero",
                "dni": "66666666F",
                "email": "pablo@test.com",
                "phone": "600 111 222",
                "license_number": "Nivel II",
                "specialty": "Iniciación",
                "notes": "",
                "availabilities-TOTAL_FORMS": "1",
                "availabilities-INITIAL_FORMS": "0",
                "availabilities-MIN_NUM_FORMS": "0",
                "availabilities-MAX_NUM_FORMS": "1000",
                "availabilities-0-weekday": "1",
                "availabilities-0-start_time": "09:00",
                "availabilities-0-end_time": "14:00",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Coach.objects.count(), 2)
        self.assertTrue(CoachAvailability.objects.filter(coach__dni="66666666F").exists())
        self.assertTrue(AuditLog.objects.filter(action="CREATE", entity="Coach").exists())

    def test_list_and_update_coach(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("coach_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Nuria")

        response = self.client.post(
            reverse("coach_update", args=[self.coach.pk]),
            {
                "first_name": "Nuria",
                "last_name": "Gil",
                "dni": "77777777G",
                "email": "",
                "phone": "600 333 555",
                "license_number": "Nivel III",
                "specialty": "Competición",
                "notes": "",
                "availabilities-TOTAL_FORMS": "1",
                "availabilities-INITIAL_FORMS": "1",
                "availabilities-MIN_NUM_FORMS": "0",
                "availabilities-MAX_NUM_FORMS": "1000",
                "availabilities-0-id": str(self.availability.pk),
                "availabilities-0-coach": str(self.coach.pk),
                "availabilities-0-weekday": "0",
                "availabilities-0-start_time": "17:00",
                "availabilities-0-end_time": "21:00",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.coach.refresh_from_db()
        self.assertEqual(self.coach.phone, "600 333 555")
        self.assertTrue(AuditLog.objects.filter(action="UPDATE", entity="Coach").exists())

    def test_deactivate_coach_is_logical(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("coach_deactivate", args=[self.coach.pk]))
        self.assertEqual(response.status_code, 302)
        self.coach.refresh_from_db()
        self.assertFalse(self.coach.is_active)
        self.assertEqual(Coach.objects.count(), 0)
        self.assertEqual(Coach.all_objects.count(), 1)

    def test_member_cannot_manage_coaches(self):
        self.client.force_login(self.member_user)
        self.assertEqual(self.client.get(reverse("coach_list")).status_code, 403)
