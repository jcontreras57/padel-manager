from django.contrib.auth import get_user_model
from django.test import TestCase

from .models import AuditLog
from .services import log_event


class AuditServiceTests(TestCase):
    def test_log_event_stores_actor_action_and_entity(self):
        User = get_user_model()
        user = User.objects.create_user(
            username="audit_user", email="audit@test.com", password="pass1234", role="ADMIN"
        )
        log = log_event(
            actor=user,
            action="CREATE",
            entity="Member",
            object_id=10,
            changes={"member_number": "SOC-010"},
            ip_address="127.0.0.1",
        )
        self.assertEqual(AuditLog.objects.count(), 1)
        self.assertEqual(log.actor, user)
        self.assertEqual(log.object_id, "10")
        self.assertEqual(log.result, "OK")
