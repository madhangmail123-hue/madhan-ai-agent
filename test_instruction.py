
from app.instructions import (
    create_task_request,
    LOCAL_PRACTICE_URL,
)


def test_create_task_request():
    request = create_task_request(
        instruction="Use demo profile to fill the practice form.",
        url=LOCAL_PRACTICE_URL,
    )

    assert request.task_id is not None
    assert request.instruction == (
        "Use demo profile to fill the practice form."
    )
    assert request.url == LOCAL_PRACTICE_URL
    assert request.user_id is not None

    print("PASS: Task request created successfully")


if __name__ == "__main__":
    request = create_task_request(
        instruction="Use demo profile to fill the practice form.",
        url=LOCAL_PRACTICE_URL,
    )

    print("Task ID:", request.task_id)
    print("Instruction:", request.instruction)
    print("URL:", request.url)
    print("User ID:", request.user_id)
