from pathlib import Path
from playwright.sync_api import sync_playwright

from app.instructions import (
    create_task_request,
    LOCAL_PRACTICE_URL,
)
from app.profile_store import load_demo_profile
from app.planner import create_task_plan
from app.verification import verify_fields
from app.task_history import log_event


PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"


def main():
    print("=" * 45)
    print("MADHAN AI AGENT - STEP 7 DEMO")
    print("=" * 45)

    instruction = input(
        "\nWhat task should I prepare?\n"
    ).strip()

    if not instruction:
        instruction = (
            "Use the demo profile to fill the practice form "
            "and verify it."
        )

    request = create_task_request(
        instruction=instruction,
        url=LOCAL_PRACTICE_URL,
    )

    profile = load_demo_profile()
    plan = create_task_plan(request, profile)

    print(f"\nTask ID: {request.task_id}")
    print(f"Profile: {profile.full_name}")
    print(f"Plan: {plan.goal}")

    print("\n===== TASK PLAN =====")
    for number, step in enumerate(plan.steps, start=1):
        print(f"{number}. {step}")

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    expected = {
        "full_name": profile.full_name,
        "email": profile.email,
        "skills": ", ".join(profile.skills),
    }

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)

        try:
            page = browser.new_page()
            page.set_default_timeout(10000)

            print("\nOpening practice form...")
            page.goto(
                plan.url,
                wait_until="domcontentloaded",
            )

            print("Filling form fields...")

            page.locator(
                'input[name="full_name"]'
            ).fill(profile.full_name)

            page.locator(
                'input[name="email"]'
            ).fill(profile.email)

            page.locator(
                'input[name="skills"]'
            ).fill(", ".join(profile.skills))

            actual = {
                "full_name": page.locator(
                    'input[name="full_name"]'
                ).input_value(),
                "email": page.locator(
                    'input[name="email"]'
                ).input_value(),
                "skills": page.locator(
                    'input[name="skills"]'
                ).input_value(),
            }

            result = verify_fields(expected, actual)

            screenshot_path = DATA_DIR / "step7_result.png"
            page.screenshot(path=str(screenshot_path))

            print("\n===== VERIFICATION =====")
            for field, details in result["checks"].items():
                field_status = (
                    "PASS" if details["passed"] else "FAIL"
                )
                print(f"{field}: {field_status}")

            if result["passed"]:
                status = "AWAITING_USER_REVIEW"
            else:
                status = "VERIFICATION_FAILED"

            log_event(
                task_id=request.task_id,
                status=status,
                message="Verification completed.",
                details={
                    "verification": result,
                    "submission_performed": False,
                    "screenshot": str(screenshot_path),
                },
            )

            print("\n===== FINAL TASK STATUS =====")
            print(f"Status: {status}")
            print(f"Verification passed: {result['passed']}")
            print("Submission performed: No")
            print(f"Screenshot saved: {screenshot_path}")

        except Exception as error:
            print(f"\nTask failed: {error}")
            raise

        finally:
            browser.close()


if __name__ == "__main__":
    main()