from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class RoleAccessTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.admin = User.objects.create_user(
            username="admin_test", email="admin@test.com", password="pass1234", role="ADMIN"
        )
        self.staff = User.objects.create_user(
            username="staff_test", email="staff@test.com", password="pass1234", role="STAFF"
        )
        self.member = User.objects.create_user(
            username="member_test", email="member@test.com", password="pass1234", role="MEMBER"
        )
        self.coach = User.objects.create_user(
            username="coach_test", email="coach@test.com", password="pass1234", role="COACH"
        )

    def test_login_required_redirects_anonymous(self):
        response = self.client.get(reverse("member_list"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

    def test_login_with_credentials(self):
        response = self.client.post(
            reverse("login"),
            {"username": "admin_test", "password": "pass1234"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("dashboard"))

    def test_logout(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("logout"))
        self.assertEqual(response.status_code, 302)

    def test_admin_and_staff_can_open_members(self):
        for user in (self.admin, self.staff):
            self.client.force_login(user)
            response = self.client.get(reverse("member_list"))
            self.assertEqual(response.status_code, 200)
            self.client.logout()

    def test_member_and_coach_get_403_on_members(self):
        for user in (self.member, self.coach):
            self.client.force_login(user)
            response = self.client.get(reverse("member_list"))
            self.assertEqual(response.status_code, 403)
            self.client.logout()

    def test_admin_can_open_audit_and_staff_cannot(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("audit_list")).status_code, 200)
        self.client.logout()

        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse("audit_list")).status_code, 403)

    def test_dashboard_available_for_all_roles(self):
        for user in (self.admin, self.staff, self.member, self.coach):
            self.client.force_login(user)
            response = self.client.get(reverse("dashboard"))
            self.assertEqual(response.status_code, 200)
            self.client.logout()
