from dataclasses import dataclass, field
from uuid import uuid4


@dataclass
class TaskRequest:
    instruction: str
    url: str
    user_id: str = "demo-user"

    task_id: str = field(
        default_factory=lambda: uuid4().hex[:12]
    )


@dataclass
class UserProfile:
    full_name: str
    email: str
    degree: str
    skills: list[str]


@dataclass
class TaskPlan:
    task_id: str
    goal: str
    url: str
    steps: list[str]
    allowed_actions: list[str]
    blocked_actions: list[str]
    requires_review: bool = True