from app.instructions import LOCAL_PRACTICE_URL
from app.models import TaskPlan, TaskRequest, UserProfile


def create_task_plan(
    request: TaskRequest,
    profile: UserProfile,
) -> TaskPlan:

    if request.url != LOCAL_PRACTICE_URL:
        raise ValueError(
            "No plan exists for this website yet."
        )

    if not profile.full_name.strip():
        raise ValueError("Profile name is missing.")

    if not profile.email.strip():
        raise ValueError("Profile email is missing.")

    if not profile.skills:
        raise ValueError("Profile skills are missing.")

    steps = [
        "Open the local practice form.",
        "Fill the Full name field.",
        "Fill the Email field.",
        "Fill the Skills field.",
        "Read the values back from the form.",
        "Compare actual values with expected values.",
        "Stop and wait for user review.",
    ]

    allowed_actions = [
        "navigate",
        "read_page",
        "fill_fields",
        "read_back",
        "take_screenshot",
    ]

    blocked_actions = [
        "submit_form",
        "make_payment",
        "purchase",
        "send_message",
        "delete_data",
        "change_account",
    ]

    return TaskPlan(
        task_id=request.task_id,
        goal="Prepare and verify the local practice form.",
        url=request.url,
        steps=steps,
        allowed_actions=allowed_actions,
        blocked_actions=blocked_actions,
        requires_review=True,
    )