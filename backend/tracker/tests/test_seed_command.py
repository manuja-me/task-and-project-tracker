import os
from io import StringIO
from unittest.mock import patch
from uuid import UUID

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase

from tracker.models import Project, ProjectMembership, Task, TaskStatus, Tracker, TrackerKind

UNIVERSITY_PORTAL_ID = UUID("11111111-1111-1111-1111-111111111111")
CAMPUS_MOBILE_APP_ID = UUID("22222222-2222-2222-2222-222222222222")

VALID_TRANSITIONS = {
    (TaskStatus.TODO, TaskStatus.IN_PROGRESS),
    (TaskStatus.IN_PROGRESS, TaskStatus.DONE),
}


class SeedCommandTests(TestCase):
    def _run_seed(self) -> None:
        call_command("seed", stdout=StringIO())

    def test_seed_is_idempotent(self):
        self._run_seed()
        first_counts = (
            User.objects.count(),
            Project.objects.count(),
            ProjectMembership.objects.count(),
            Task.objects.count(),
            Tracker.objects.count(),
        )

        self._run_seed()
        second_counts = (
            User.objects.count(),
            Project.objects.count(),
            ProjectMembership.objects.count(),
            Task.objects.count(),
            Tracker.objects.count(),
        )

        self.assertEqual(first_counts, (3, 2, 2, 5, 10))
        self.assertEqual(second_counts, first_counts)

        self.assertEqual(
            Project.objects.get(id=UNIVERSITY_PORTAL_ID).name,
            "University Portal",
        )
        self.assertEqual(
            Project.objects.get(id=CAMPUS_MOBILE_APP_ID).name,
            "Campus Mobile App",
        )

    def test_seed_does_not_overwrite_existing_password(self):
        existing_owner = User.objects.create_user(
            username="owner",
            email="owner@example.com",
            password="custom-keep-me",
        )

        with patch.dict(os.environ, {"DEMO_PASSWORD": "new-demo-password"}):
            self._run_seed()

        existing_owner.refresh_from_db()
        self.assertTrue(existing_owner.check_password("custom-keep-me"))
        self.assertFalse(existing_owner.check_password("new-demo-password"))

        teammate = User.objects.get(username="teammate")
        self.assertTrue(teammate.check_password("new-demo-password"))

    def test_seeded_tracker_events_follow_valid_status_transitions(self):
        self._run_seed()

        tasks = Task.objects.all()
        self.assertTrue(tasks.exists())

        for task in tasks:
            events = list(
                Tracker.objects.filter(task=task).order_by("task_version")
            )
            self.assertEqual(len(events), task.version)
            self.assertEqual(
                [e.task_version for e in events],
                list(range(1, task.version + 1)),
            )

            first = events[0]
            self.assertEqual(first.kind, TrackerKind.CREATED)
            self.assertEqual(first.changes.get("status"), [None, TaskStatus.TODO])
            current_status = first.changes["status"][1]

            for event in events[1:]:
                self.assertEqual(event.kind, TrackerKind.UPDATED)
                prev_status, next_status = event.changes.get("status")
                self.assertEqual(prev_status, current_status)
                self.assertIn((prev_status, next_status), VALID_TRANSITIONS)
                current_status = next_status

            self.assertEqual(current_status, task.status)

    def test_seeded_membership_visibility(self):
        self._run_seed()

        teammate = User.objects.get(username="teammate")
        outsider = User.objects.get(username="outsider")

        self.assertEqual(ProjectMembership.objects.filter(user=teammate).count(), 2)
        self.assertEqual(ProjectMembership.objects.filter(user=outsider).count(), 0)
        self.assertEqual(Project.objects.filter(owner=outsider).count(), 0)
