from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.audit.models import AuditLog

from .models import Member


class MemberCrudTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.admin = User.objects.create_user(
            username="admin_member", email="admin_member@test.com", password="pass1234", role="ADMIN"
        )
        self.staff = User.objects.create_user(
            username="staff_member", email="staff_member@test.com", password="pass1234", role="STAFF"
        )
        self.member_user = User.objects.create_user(
            username="member_role", email="member_role@test.com", password="pass1234", role="MEMBER"
        )
        self.member = Member.objects.create(
            member_number="SOC-001",
            first_name="Ana",
            last_name="Torres",
            dni="11111111A",
            phone="600 111 111",
            email="ana@test.com",
            join_date=date(2025, 1, 12),
        )

    def test_create_member_and_audit(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("member_create"),
            {
                "member_number": "SOC-002",
                "first_name": "Luis",
                "last_name": "Martín",
                "dni": "22222222B",
                "email": "luis@test.com",
                "phone": "600 222 222",
                "address": "",
                "city": "",
                "postal_code": "",
                "birth_date": "",
                "join_date": "2026-12-07",
                "notes": "",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Member.all_objects.filter(member_number="SOC-002").exists())
        created = Member.all_objects.get(member_number="SOC-002")
        self.assertTrue(AuditLog.objects.filter(action="CREATE", entity="Member", object_id=str(created.pk)).exists())

    def test_duplicate_member_is_rejected(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("member_create"),
            {
                "member_number": "SOC-001",
                "first_name": "Otra",
                "last_name": "Persona",
                "dni": "99999999Z",
                "phone": "600 999 999",
                "join_date": "2026-12-07",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Member.all_objects.count(), 1)

    def test_search_members(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("member_list"), {"q": "Ana"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ana Torres")

    def test_update_member_and_audit(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("member_update", args=[self.member.pk]),
            {
                "member_number": "SOC-001",
                "first_name": "Ana",
                "last_name": "Torres",
                "dni": "11111111A",
                "email": "ana@test.com",
                "phone": "600 111 222",
                "address": "",
                "city": "",
                "postal_code": "",
                "birth_date": "",
                "join_date": "2025-01-12",
                "notes": "",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.member.refresh_from_db()
        self.assertEqual(self.member.phone, "600 111 222")
        self.assertTrue(AuditLog.objects.filter(action="UPDATE", entity="Member").exists())

    def test_deactivate_member_is_logical(self):
        self.client.force_login(self.staff)
        response = self.client.post(reverse("member_deactivate", args=[self.member.pk]))
        self.assertEqual(response.status_code, 302)
        self.member.refresh_from_db()
        self.assertFalse(self.member.is_active)
        self.assertIsNotNone(self.member.deactivated_at)
        self.assertEqual(Member.objects.count(), 0)
        self.assertEqual(Member.all_objects.count(), 1)
        self.assertTrue(AuditLog.objects.filter(action="DEACTIVATE", entity="Member").exists())

    def test_member_role_cannot_create(self):
        self.client.force_login(self.member_user)
        response = self.client.get(reverse("member_create"))
        self.assertEqual(response.status_code, 403)
