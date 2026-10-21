PROTECTED_ACTIONS = {
    "submit_form",
    "submit_application",
    "make_payment",
    "purchase",
    "send_message",
    "delete_data",
    "change_account",
    "upload_document",
}


def verify_fields(
    expected: dict[str, str],
    actual: dict[str, str],
) -> dict:

    checks = {}

    for field_name, expected_value in expected.items():

        actual_value = actual.get(field_name, "")

        passed = (
            isinstance(actual_value, str)
            and actual_value.strip()
            == expected_value.strip()
        )

        checks[field_name] = {
            "passed": passed
        }

    all_passed = (
        bool(checks)
        and all(
            item["passed"]
            for item in checks.values()
        )
    )

    return {
        "passed": all_passed,
        "checks": checks,
    }


def action_requires_approval(action: str) -> bool:
    normalized_action = (
        action.strip().lower().replace(" ", "_")
    )

    return normalized_action in PROTECTED_ACTIONS


def may_perform_action(
    action: str,
    user_approved: bool = False,
) -> bool:

    if action_requires_approval(action):
        return user_approved is True

    return True