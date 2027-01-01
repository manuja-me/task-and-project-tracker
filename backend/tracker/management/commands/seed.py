import os
from datetime import timedelta
from uuid import UUID

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction

from tracker.models import (
    Project,
    ProjectMembership,
    Task,
    TaskStatus,
    Tracker,
    TrackerKind,
)
from tracker.selectors.projects import get_colombo_today

UNIVERSITY_PORTAL_ID = UUID("11111111-1111-1111-1111-111111111111")
CAMPUS_MOBILE_APP_ID = UUID("22222222-2222-2222-2222-222222222222")

TASK_SCHEMA_ID = UUID("11111111-1111-1111-1111-000000000001")
TASK_SELECTORS_ID = UUID("11111111-1111-1111-1111-000000000002")
TASK_OVERDUE_ID = UUID("11111111-1111-1111-1111-000000000003")
TASK_WIREFRAMES_ID = UUID("22222222-2222-2222-2222-000000000001")
TASK_CI_PIPELINE_ID = UUID("22222222-2222-2222-2222-000000000002")


def _get_or_create_demo_user(username: str, email: str, password: str) -> tuple[User, bool]:
    user, created = User.objects.get_or_create(
        username=username,
        defaults={"email": email},
    )
    if created:
        user.set_password(password)
        user.save(update_fields=["password"])
    return user, created


def _ensure_status_history(
    task: Task,
    target_status: str,
    creator: User,
    updater: User,
) -> None:
    events = [
        (1, creator, TrackerKind.CREATED, {"status": [None, TaskStatus.TODO]}),
    ]
    if target_status in (TaskStatus.IN_PROGRESS, TaskStatus.DONE):
        events.append(
            (
                2,
                updater,
                TrackerKind.UPDATED,
                {"status": [TaskStatus.TODO, TaskStatus.IN_PROGRESS]},
            )
        )
    if target_status == TaskStatus.DONE:
        events.append(
            (
                3,
                updater,
                TrackerKind.UPDATED,
                {"status": [TaskStatus.IN_PROGRESS, TaskStatus.DONE]},
            )
        )

    for version, actor, kind, changes in events:
        Tracker.objects.get_or_create(
            task=task,
            task_version=version,
            defaults={
                "actor": actor,
                "actor_username": actor.username,
                "kind": kind,
                "changes": changes,
            },
        )


class Command(BaseCommand):
    help = "Idempotently seed demo users, projects, memberships, tasks, and tracker history."

    @transaction.atomic
    def handle(self, *args, **options):
        demo_password = os.environ.get("DEMO_PASSWORD", "demo12345")

        owner, _ = _get_or_create_demo_user("owner", "owner@example.com", demo_password)
        teammate, _ = _get_or_create_demo_user(
            "teammate", "teammate@example.com", demo_password
        )
        _get_or_create_demo_user("outsider", "outsider@example.com", demo_password)

        university_portal, _ = Project.objects.get_or_create(
            id=UNIVERSITY_PORTAL_ID,
            defaults={
                "name": "University Portal",
                "description": "Student portal rebuild and semester tracking.",
                "owner": owner,
            },
        )
        campus_mobile_app, _ = Project.objects.get_or_create(
            id=CAMPUS_MOBILE_APP_ID,
            defaults={
                "name": "Campus Mobile App",
                "description": "Cross-platform campus companion app.",
                "owner": owner,
            },
        )

        ProjectMembership.objects.get_or_create(
            project=university_portal,
            user=teammate,
        )
        ProjectMembership.objects.get_or_create(
            project=campus_mobile_app,
            user=teammate,
        )

        today = get_colombo_today()

        task_specs = [
            {
                "id": TASK_SCHEMA_ID,
                "project": university_portal,
                "title": "Set up PostgreSQL schema",
                "description": "Verify constraints, indexes, and initial migrations.",
                "assignee": owner,
                "status": TaskStatus.DONE,
                "due_date": today - timedelta(days=2),
                "version": 3,
                "creator": owner,
                "updater": owner,
            },
            {
                "id": TASK_SELECTORS_ID,
                "project": university_portal,
                "title": "Build project visibility selectors",
                "description": "Scope projects via owner or ProjectMembership Exists subquery.",
                "assignee": teammate,
                "status": TaskStatus.IN_PROGRESS,
                "due_date": today + timedelta(days=5),
                "version": 2,
                "creator": owner,
                "updater": teammate,
            },
            {
                "id": TASK_OVERDUE_ID,
                "project": university_portal,
                "title": "Review overdue task edge cases",
                "description": "Check Asia/Colombo date boundary rules for active tasks.",
                "assignee": owner,
                "status": TaskStatus.TODO,
                "due_date": today - timedelta(days=1),
                "version": 1,
                "creator": owner,
                "updater": owner,
            },
            {
                "id": TASK_WIREFRAMES_ID,
                "project": campus_mobile_app,
                "title": "Draft mobile wireframes",
                "description": "Outline navigation flow for project list and task details.",
                "assignee": teammate,
                "status": TaskStatus.TODO,
                "due_date": None,
                "version": 1,
                "creator": owner,
                "updater": teammate,
            },
            {
                "id": TASK_CI_PIPELINE_ID,
                "project": campus_mobile_app,
                "title": "Configure CI test pipeline",
                "description": "Ensure lint, typecheck, and Django checks run on PRs.",
                "assignee": teammate,
                "status": TaskStatus.DONE,
                "due_date": today + timedelta(days=3),
                "version": 3,
                "creator": owner,
                "updater": teammate,
            },
        ]

        for spec in task_specs:
            task, _ = Task.objects.get_or_create(
                id=spec["id"],
                defaults={
                    "project": spec["project"],
                    "title": spec["title"],
                    "description": spec["description"],
                    "assignee": spec["assignee"],
                    "status": spec["status"],
                    "due_date": spec["due_date"],
                    "version": spec["version"],
                },
            )
            _ensure_status_history(
                task=task,
                target_status=spec["status"],
                creator=spec["creator"],
                updater=spec["updater"],
            )

        self.stdout.write(self.style.SUCCESS("Demo data seeded successfully."))
