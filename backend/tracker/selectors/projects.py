from datetime import date
from uuid import UUID
from zoneinfo import ZoneInfo

from django.db.models import Exists, OuterRef, Q, QuerySet
from django.utils import timezone

from tracker.models import Project, ProjectMembership, Task, TaskStatus

COLOMBO_TZ = ZoneInfo("Asia/Colombo")


def get_colombo_today() -> date:
    """Return today's calendar date in the Asia/Colombo (+05:30) timezone."""
    return timezone.now().astimezone(COLOMBO_TZ).date()


def is_task_overdue(task: Task, today: date | None = None) -> bool:
    """Return True if an active, non-DONE task has a due_date before today in Asia/Colombo."""
    if task.deleted_at is not None:
        return False
    if task.status == TaskStatus.DONE:
        return False
    if task.due_date is None:
        return False
    reference_date = today if today is not None else get_colombo_today()
    return task.due_date < reference_date


def get_visible_projects(user) -> QuerySet[Project]:
    """Return projects owned by user or where user has a ProjectMembership."""
    if not user or not user.is_authenticated:
        return Project.objects.none()

    membership_exists = ProjectMembership.objects.filter(
        project=OuterRef("pk"),
        user=user,
    )
    return Project.objects.filter(Q(owner=user) | Exists(membership_exists))


def get_project_for_user(project_id: UUID | str, user) -> Project | None:
    """Return a visible project by ID with owner preloaded, or None if not found/visible."""
    return get_visible_projects(user).select_related("owner").filter(pk=project_id).first()


def get_user_role(project: Project, user) -> str | None:
    """Return 'OWNER', 'MEMBER', or None for the given user on project."""
    if not user or not user.is_authenticated:
        return None
    if project.owner_id == user.pk:
        return "OWNER"
    if ProjectMembership.objects.filter(project=project, user=user).exists():
        return "MEMBER"
    return None


def get_project_roster(project: Project) -> list[dict]:
    """Return project roster: owner first, then members ordered by joined_at."""
    roster = [
        {
            "user": project.owner,
            "role": "OWNER",
            "joined_at": project.created_at,
        }
    ]
    memberships = (
        ProjectMembership.objects.filter(project=project)
        .exclude(user_id=project.owner_id)
        .select_related("user")
        .order_by("joined_at", "id")
    )
    for membership in memberships:
        roster.append(
            {
                "user": membership.user,
                "role": "MEMBER",
                "joined_at": membership.joined_at,
            }
        )
    return roster
