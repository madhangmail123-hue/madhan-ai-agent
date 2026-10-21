from app.verification import (
    verify_fields,
    may_perform_action,
)

expected = {
    "full_name": "Demo Student",
    "email": "demo.student@example.com",
}

correct_values = {
    "full_name": "Demo Student",
    "email": "demo.student@example.com",
}

wrong_values = {
    "full_name": "Wrong Name",
    "email": "demo.student@example.com",
}

print(
    "Correct values passed:",
    verify_fields(expected, correct_values),
)

print(
    "Wrong values passed:",
    verify_fields(expected, wrong_values),
)

print(
    "Submit without approval allowed:",
    may_perform_action(
        "submit_form",
        user_approved=False,
    ),
)

print(
    "Submit with approval allowed:",
    may_perform_action(
        "submit_form",
        user_approved=True,
    ),
)