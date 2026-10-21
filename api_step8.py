from pathlib import Path
import sys
import asyncio

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from playwright.async_api import async_playwright


# Windows subprocess compatibility
if sys.platform == "win32":
    asyncio.set_event_loop_policy(
        asyncio.WindowsProactorEventLoopPolicy()
    )


app = FastAPI(
    title="Madhan AI Agent",
    description="Task planning and local browser execution",
    version="0.2.0",
)

ALLOWED_URL = "http://127.0.0.1:8010/practice_form.html"

PROJECT_DIR = Path(__file__).resolve().parent
SCREENSHOT_PATH = PROJECT_DIR / "data" / "step9_result.png"


class TaskRequest(BaseModel):
    instruction: str = Field(min_length=1, max_length=1000)
    url: str

    full_name: str = Field(
        default="Demo Student",
        max_length=100,
    )
    email: str = Field(
        default="demo.student@example.com",
        max_length=200,
    )
    skills: str = Field(
        default="Python, Java, Web Development",
        max_length=300,
    )


def validate_request(request: TaskRequest):
    instruction = request.instruction.strip()

    if not instruction:
        raise HTTPException(
            status_code=400,
            detail="Instruction cannot be empty.",
        )

    submitted_url = request.url.strip().rstrip("/")
    allowed_url = ALLOWED_URL.rstrip("/")

    if submitted_url != allowed_url:
        raise HTTPException(
            status_code=403,
            detail={
                "message": "URL is not allowed.",
                "expected_url": ALLOWED_URL,
                "received_url": request.url,
            },
        )

    return instruction


@app.get("/health")
def health_check():
    return {
        "status": "running",
        "project": "Madhan AI Agent",
        "version": "0.2.0",
    }


@app.post("/plan")
def create_plan(request: TaskRequest):
    instruction = validate_request(request)

    return {
        "task": instruction,
        "url": ALLOWED_URL,
        "status": "PLAN_READY",
        "plan": [
            "Open the approved local practice form.",
            "Prepare profile data from the request.",
            "Fill the permitted form fields.",
            "Read back and verify the values.",
            "Stop for user review.",
        ],
        "submission_performed": False,
    }


@app.post("/execute")
async def execute_demo(request: TaskRequest):
    instruction = validate_request(request)

    expected = {
        "full_name": request.full_name,
        "email": request.email,
        "skills": request.skills,
    }

    SCREENSHOT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    try:
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(
                headless=True
            )

            try:
                page = await browser.new_page()

                await page.goto(
                    ALLOWED_URL,
                    wait_until="domcontentloaded",
                    timeout=15000,
                )

                await page.locator("#full_name").fill(
                    expected["full_name"]
                )
                await page.locator("#email").fill(
                    expected["email"]
                )
                await page.locator("#skills").fill(
                    expected["skills"]
                )

                actual = {
                    "full_name": await page.locator(
                        "#full_name"
                    ).input_value(),
                    "email": await page.locator(
                        "#email"
                    ).input_value(),
                    "skills": await page.locator(
                        "#skills"
                    ).input_value(),
                }

                verification = {
                    field: actual[field] == expected[field]
                    for field in expected
                }

                await page.screenshot(
                    path=str(SCREENSHOT_PATH),
                    full_page=True,
                )

                passed = all(verification.values())

                return {
                    "task": instruction,
                    "status": (
                        "AWAITING_USER_REVIEW"
                        if passed
                        else "VERIFICATION_FAILED"
                    ),
                    "verification": verification,
                    "actual_values": actual,
                    "submission_performed": False,
                    "screenshot": str(SCREENSHOT_PATH),
                }

            finally:
                await browser.close()

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=(
                f"Browser execution failed: "
                f"{type(exc).__name__}: {exc}"
            ),
        ) from exc