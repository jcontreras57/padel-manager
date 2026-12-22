from datetime import time

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.audit.models import AuditLog

from .models import ClubConfig


class ClubConfigTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.admin = User.objects.create_user(
            username="admin_config", email="admin_config@test.com", password="pass1234", role="ADMIN"
        )
        self.staff = User.objects.create_user(
            username="staff_config", email="staff_config@test.com", password="pass1234", role="STAFF"
        )

    def test_singleton(self):
        first = ClubConfig.get_solo()
        second = ClubConfig.get_solo()
        self.assertEqual(first.pk, second.pk)
        self.assertEqual(ClubConfig.objects.count(), 1)

    def test_admin_can_update_config(self):
        config = ClubConfig.get_solo()
        self.client.force_login(self.admin)
        response = self.client.get(reverse("club_config"))
        self.assertEqual(response.status_code, 200)

        response = self.client.post(
            reverse("club_config"),
            {
                "name": "PadelClub Valencia",
                "legal_name": "PadelClub SL",
                "cif": "B12345678",
                "address": "Calle de la Pista, 12",
                "city": "Valencia",
                "postal_code": "46000",
                "phone": "960 000 000",
                "email": "info@padelclub.test",
                "website": "",
                "opening_time": "08:00",
                "closing_time": "22:00",
                "slot_minutes": "60",
                "confirmation_minutes": "15",
                "max_advance_days": "7",
                "timezone": "Europe/Madrid",
            },
        )
        self.assertEqual(response.status_code, 302)
        config.refresh_from_db()
        self.assertEqual(config.slot_minutes, 60)
        self.assertTrue(AuditLog.objects.filter(action="UPDATE", entity="ClubConfig").exists())

    def test_staff_cannot_edit_config(self):
        ClubConfig.get_solo()
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse("club_config")).status_code, 403)
