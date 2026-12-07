from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.audit.models import AuditLog

from .models import Court


class CourtCrudTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.admin = User.objects.create_user(
            username="admin_court", email="admin_court@test.com", password="pass1234", role="ADMIN"
        )
        self.member_user = User.objects.create_user(
            username="member_court", email="member_court@test.com", password="pass1234", role="MEMBER"
        )
        self.court = Court.objects.create(name="Pista 1", court_type="INDOOR", surface="Césped")

    def test_create_court_and_audit(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("court_create"),
            {"name": "Pista 2", "court_type": "OUTDOOR", "surface": "Cemento", "observations": ""},
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Court.all_objects.filter(name="Pista 2").exists())
        self.assertTrue(AuditLog.objects.filter(action="CREATE", entity="Court").exists())

    def test_duplicate_name_is_rejected(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("court_create"),
            {"name": "Pista 1", "court_type": "INDOOR", "surface": "", "observations": ""},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Court.all_objects.count(), 1)

    def test_update_court_and_audit(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("court_update", args=[self.court.pk]),
            {"name": "Pista 1", "court_type": "PANORAMIC", "surface": "Césped", "observations": ""},
        )
        self.assertEqual(response.status_code, 302)
        self.court.refresh_from_db()
        self.assertEqual(self.court.court_type, "PANORAMIC")
        self.assertTrue(AuditLog.objects.filter(action="UPDATE", entity="Court").exists())

    def test_deactivate_court_is_logical(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("court_deactivate", args=[self.court.pk]))
        self.assertEqual(response.status_code, 302)
        self.court.refresh_from_db()
        self.assertFalse(self.court.is_active)
        self.assertEqual(Court.objects.count(), 0)
        self.assertEqual(Court.all_objects.count(), 1)
        self.assertTrue(AuditLog.objects.filter(action="DEACTIVATE", entity="Court").exists())

    def test_member_role_cannot_open_courts(self):
        self.client.force_login(self.member_user)
        response = self.client.get(reverse("court_list"))
        self.assertEqual(response.status_code, 403)
