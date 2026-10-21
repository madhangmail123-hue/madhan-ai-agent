from app.instructions import (
    create_task_request,
    LOCAL_PRACTICE_URL,
)


request = create_task_request(
    instruction="Use demo profile to fill the practice form.",
    url=LOCAL_PRACTICE_URL,
)

print("Task ID:", request.task_id)
print("Instruction:", request.instruction)
print("URL:", request.url)
print("User ID:", request.user_id)