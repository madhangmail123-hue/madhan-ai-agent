
from app.verification import (
    verify_fields,
    may_perform_action,
)


def test_correct_values_pass_verification():
    expected = {
        "full_name": "Demo Student",
        "email": "demo.student@example.com",
    }

    actual = {
        "full_name": "Demo Student",
        "email": "demo.student@example.com",
    }

    result = verify_fields(expected, actual)

    if isinstance(result, dict):
        assert all(result.values()), (
            f"Correct values should pass verification, got: {result}"
        )
    else:
        assert result is True, (
            f"Correct values should pass verification, got: {result}"
        )

    print("PASS: Correct values verified")


def test_wrong_values_fail_verification():
    expected = {
        "full_name": "Demo Student",
        "email": "demo.student@example.com",
    }

    actual = {
        "full_name": "Wrong Name",
        "email": "demo.student@example.com",
    }

    result = verify_fields(expected, actual)

    if isinstance(result, dict):
        assert not all(result.values()), (
            f"Wrong values should fail verification, got: {result}"
        )
    else:
        assert result is False, (
            f"Wrong values should fail verification, got: {result}"
        )

    print("PASS: Incorrect values rejected")


def test_submit_without_approval_is_blocked():
    result = may_perform_action(
        "submit_form",
        user_approved=False,
    )

    assert result is False, (
        f"Submission must be blocked without approval, got: {result}"
    )

    print("PASS: Submission blocked without approval")


def test_submit_with_approval_is_allowed():
    result = may_perform_action(
        "submit_form",
        user_approved=True,
    )

    assert result is True, (
        f"Submission should be allowed with approval, got: {result}"
    )

    print("PASS: Submission allowed with approval")
