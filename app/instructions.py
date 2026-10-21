from urllib.parse import urlsplit

from app.models import TaskRequest


LOCAL_PRACTICE_URL = (
    "http://127.0.0.1:8000/practice_form.html"
)


def create_task_request(
    instruction: str,
    url: str,
    user_id: str = "demo-user",
) -> TaskRequest:

    instruction = instruction.strip()
    url = url.strip()

    if not instruction:
        raise ValueError(
            "Please enter a task instruction."
        )

    if len(instruction) > 1000:
        raise ValueError(
            "Instruction must be 1000 characters or less."
        )

    # This is deliberately restricted to our local test page.
    parts = urlsplit(url)

    allowed_url = (
        parts.scheme == "http"
        and parts.hostname == "127.0.0.1"
        and parts.port == 8000
        and parts.path == "/practice_form.html"
        and not parts.username
        and not parts.password
        and not parts.query
        and not parts.fragment
    )

    if not allowed_url:
        raise ValueError(
            "For this prototype, use only the local "
            "practice form URL: "
            + LOCAL_PRACTICE_URL
        )

    return TaskRequest(
        instruction=instruction,
        url=url,
        user_id=user_id,
    )