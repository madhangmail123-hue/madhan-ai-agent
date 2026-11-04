
import requests

BASE_URL = "http://127.0.0.1:8003"
PRACTICE_URL = "http://127.0.0.1:8010/practice_form.html"

VALID_PAYLOAD = {
    "instruction": (
        "Fill the form with my details and verify "
        "the fields without submitting."
    ),
    "url": PRACTICE_URL,
    "full_name": "Madhan Automation Test",
    "email": "madhan.automation@example.com",
    "skills": "Python, Playwright, AI Agents",
    "course": "python",
}


def test_health():
    response = requests.get(
        f"{BASE_URL}/health",
        timeout=10,
    )

    assert response.status_code == 200, response.text
    print("PASS: Health endpoint")


def test_valid_form_execution():
    response = requests.post(
        f"{BASE_URL}/execute",
        json=VALID_PAYLOAD,
        timeout=60,
    )

    assert response.status_code == 200, response.text

    result = response.json()

    assert result["status"] == "AWAITING_USER_REVIEW"
    assert result["verification"]["full_name"] is True
    assert result["verification"]["email"] is True
    assert result["verification"]["skills"] is True

    assert (
        result["actual_values"]["full_name"]
        == VALID_PAYLOAD["full_name"]
    )
    assert (
        result["actual_values"]["email"]
        == VALID_PAYLOAD["email"]
    )
    assert (
        result["actual_values"]["skills"]
        == VALID_PAYLOAD["skills"]
    )

    assert result["submission_performed"] is False
    print("PASS: Form execution and verification")


def test_unauthorized_url():
    unauthorized_urls = [
        "https://example.com/",
        "http://127.0.0.1:8003/docs",
        "not-a-valid-url",
        "http://127.0.0.1:8010/practice_form.html/",
        "http://127.0.0.1:8011/practice_form.html",
        "http://user:pass@127.0.0.1:8010/practice_form.html",
        "http://127.0.0.1:8010/practice_form.html?next=example",
        "http://127.0.0.1:8010/practice_form.html#section",
        "http://127.0.0.1.evil.example:8010/practice_form.html",
        "http://localhost:8010/practice_form.html",
    ]

    for unauthorized_url in unauthorized_urls:
        payload = {
            **VALID_PAYLOAD,
            "url": unauthorized_url,
        }

        response = requests.post(
            f"{BASE_URL}/execute",
            json=payload,
            timeout=15,
        )

        assert response.status_code == 403, (
            f"Expected HTTP 403 for {unauthorized_url}, "
            f"but got HTTP {response.status_code}. "
            f"Response: {response.text}"
        )

        result = response.json()

        assert (
            result["detail"]["message"] == "URL is not allowed."
        ), (
            f"Unexpected error message for {unauthorized_url}: "
            f"{result}"
        )

    print(
        f"PASS: All {len(unauthorized_urls)} "
        "unauthorized URL checks"
    )
def test_unsupported_instruction():
    payload = {
        **VALID_PAYLOAD,
        "instruction": "Tell me a joke.",
    }

    response = requests.post(
        f"{BASE_URL}/plan",
        json=payload,
        timeout=15,
    )

    assert response.status_code == 400, response.text
    assert "Unsupported instruction" in response.json()["detail"]

    print("PASS: Unsupported instruction rejected")


def test_missing_required_field():
    payload = VALID_PAYLOAD.copy()
    payload.pop("email")

    response = requests.post(
        f"{BASE_URL}/execute",
        json=payload,
        timeout=15,
    )

    assert response.status_code == 422, response.text

    print("PASS: Missing required field rejected")


def test_task_history():
    response = requests.get(
        f"{BASE_URL}/history",
        params={"limit": 20},
        timeout=15,
    )

    assert response.status_code == 200, response.text

    result = response.json()

    assert "count" in result
    assert "events" in result
    assert result["count"] == len(result["events"])
    assert result["count"] <= 20

    print("PASS: Task history endpoint")