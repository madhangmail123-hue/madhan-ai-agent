import asyncio
from pathlib import Path

from app.browser_executor import execute_local_form


async def main():
    result = await execute_local_form(
        url="http://127.0.0.1:8010/practice_form.html",
        allowed_host="127.0.0.1",
        allowed_port=8010,
        allowed_path="/practice_form.html",
        profile={
            "full_name": "Madhan Automation Test",
            "email": "madhan.automation@example.com",
            "skills": "Python, Playwright, AI Agents",
            "course": "python",
        },
        screenshot_path=Path("data") / "executor_test.png",
    )

    print("Execution status:", result["status"])
    print("Mapped fields:", result["mapped_field_count"])
    print("Verification passed:", result["verification_passed"])
    print("Submission performed:", result["submission_performed"])
    print("Screenshot:", result["screenshot"])

    for selector, details in result["field_results"].items():
        print(f"{selector}: {details}")


if __name__ == "__main__":
    asyncio.run(main())