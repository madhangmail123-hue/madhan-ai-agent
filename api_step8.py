from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

import asyncio
import logging
import re
import sys

from playwright.async_api import async_playwright

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field, field_validator

from instruction_parser import parse_instruction
from app.task_history import log_event, read_history

from dynamic_form import (
    field_matches_alias,
    make_field_selector,
    detect_form_fields,
    map_profile_to_fields,
    fill_mapped_fields,
)


# --------------------------------------------------
# LOGGING
# --------------------------------------------------

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("madhan_ai_agent")


# --------------------------------------------------
# WINDOWS PLAYWRIGHT COMPATIBILITY
# --------------------------------------------------

if sys.platform == "win32":
    asyncio.set_event_loop_policy(
        asyncio.WindowsProactorEventLoopPolicy()
    )


# --------------------------------------------------
# FASTAPI APPLICATION
# --------------------------------------------------

APP_VERSION = "0.8.0"

app = FastAPI(
    title="Madhan AI Agent",
    description=(
        "Task planning, restricted local browser execution, "
        "dynamic form filling, verification, and task history"
    ),
    version=APP_VERSION,
)


# --------------------------------------------------
# SECURITY CONFIGURATION
# --------------------------------------------------

ALLOWED_URL = "http://127.0.0.1:8010/practice_form.html"

ALLOWED_HOST = "127.0.0.1"
ALLOWED_PORT = 8010
ALLOWED_PATH = "/practice_form.html"

ALLOWED_COURSES = {
    "python",
    "java",
    "web-development",
}

PROJECT_DIR = Path(__file__).resolve().parent
SCREENSHOT_DIR = PROJECT_DIR / "data" / "screenshots"


# --------------------------------------------------
# SUPPORTED PROFILE FIELD ALIASES
# --------------------------------------------------

FIELD_ALIASES = {
    "full_name": {
        "full_name",
        "fullname",
        "full name",
        "name",
    },
    "email": {
        "email",
        "email_address",
        "email address",
    },
    "skills": {
        "skills",
        "skill",
    },
    "course": {
        "course",
        "preferred course",
        "course name",
    },
}


# --------------------------------------------------
# REQUEST MODEL
# --------------------------------------------------

class TaskRequest(BaseModel):
    instruction: str = Field(min_length=1, max_length=1000)
    url: str = Field(min_length=1, max_length=2048)

    full_name: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=1, max_length=200)
    skills: str = Field(min_length=1, max_length=300)
    course: str = Field(min_length=1, max_length=100)

    @field_validator(
        "instruction",
        "url",
        "full_name",
        "email",
        "skills",
        "course",
    )
    @classmethod
    def reject_whitespace_only(cls, value: str) -> str:
        if not value.strip():
            raise ValueError(
                "This field cannot be empty or whitespace."
            )

        return value

    @field_validator("course")
    @classmethod
    def normalize_course(cls, value: str) -> str:
        return value.strip().lower()


# --------------------------------------------------
# REQUEST VALIDATION
# --------------------------------------------------

def validate_request(request: TaskRequest) -> str:
    """
    Validate the request before browser execution.

    Only the configured local practice URL and supported
    courses are accepted.
    """

    instruction = request.instruction.strip()

    # Validate the requested URL.
    try:
        parsed = urlsplit(request.url.strip())

        valid_url = (
            parsed.scheme == "http"
            and parsed.hostname == ALLOWED_HOST
            and parsed.port == ALLOWED_PORT
            and parsed.path == ALLOWED_PATH
            and parsed.username is None
            and parsed.password is None
            and parsed.query == ""
            and parsed.fragment == ""
        )

    except ValueError:
        valid_url = False

    if not valid_url:
        raise HTTPException(
            status_code=403,
            detail={
                "message": "URL is not allowed.",
                "expected_url": ALLOWED_URL,
            },
        )

    # Validate email format.
    email = request.email.strip()

    if not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        email,
    ):
        raise HTTPException(
            status_code=400,
            detail="Please provide a valid email address.",
        )

    # Validate the course before launching the browser.
    course = request.course.strip().lower()

    if course not in ALLOWED_COURSES:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Unsupported course.",
                "allowed_courses": sorted(ALLOWED_COURSES),
            },
        )

    return instruction


# --------------------------------------------------
# TASK HISTORY HELPER
# Store minimal information; avoid logging profile values.
# --------------------------------------------------

def record_event(
    task_id: str,
    status: str,
    message: str,
    details: dict,
) -> None:
    try:
        log_event(
            task_id=task_id,
            status=status,
            message=message,
            details=details,
        )

    except Exception:
        logger.exception(
            "Failed to record task history."
        )


# --------------------------------------------------
# FIELD METADATA HELPERS
# --------------------------------------------------

def find_field_by_selector(fields, selector):
    for field in fields:
        if make_field_selector(field) == selector:
            return field

    return None


def identify_profile_key(field):
    candidates = {
        value
        for value in (
            field.get("id", ""),
            field.get("name", ""),
            field.get("label", ""),
            field.get("placeholder", ""),
        )
        if isinstance(value, str) and value.strip()
    }

    for profile_key, aliases in FIELD_ALIASES.items():
        if field_matches_alias(candidates, aliases):
            return profile_key

    return None


# --------------------------------------------------
# INSTRUCTION PARSING
# --------------------------------------------------

def parse_or_reject(instruction: str, task_id: str):
    try:
        return parse_instruction(instruction)

    except ValueError as exc:
        record_event(
            task_id=task_id,
            status="REJECTED",
            message="Unsupported instruction.",
            details={
                "browser_execution_performed": False,
                "submission_performed": False,
            },
        )

        raise HTTPException(
            status_code=400,
            detail=(
                "Unsupported instruction. "
                "Try asking to fill a form."
            ),
        ) from exc


# --------------------------------------------------
# HEALTH ENDPOINT
# --------------------------------------------------

@app.get("/health")
def health_check():
    return {
        "status": "running",
        "project": "Madhan AI Agent",
        "version": APP_VERSION,
    }


# --------------------------------------------------
# TASK HISTORY ENDPOINT
# --------------------------------------------------

@app.get("/history")
def get_task_history(
    limit: int = Query(default=20, ge=1, le=100),
):
    events = read_history(limit)

    return {
        "count": len(events),
        "events": events,
    }


# --------------------------------------------------
# PLAN ENDPOINT
# --------------------------------------------------

@app.post("/plan")
def create_plan(request: TaskRequest):
    instruction = validate_request(request)
    task_id = str(uuid4())

    parsed_result = parse_or_reject(
        instruction,
        task_id,
    )

    record_event(
        task_id=task_id,
        status="PLAN_READY",
        message="Instruction parsed successfully.",
        details={
            "browser_execution_performed": False,
            "submission_performed": False,
        },
    )

    return {
        "task_id": task_id,
        "task": instruction,
        "url": ALLOWED_URL,
        "status": "PLAN_READY",
        "instruction_plan": parsed_result,
        "browser_execution_performed": False,
        "submission_performed": False,
        "message": (
            "Instruction parsed successfully. "
            "Review the plan before browser execution."
        ),
    }


# --------------------------------------------------
# EXECUTE ENDPOINT
# --------------------------------------------------

@app.post("/execute")
async def execute_demo(request: TaskRequest):
    """
    Fill and verify the local practice form.

    The agent does not click submit buttons or submit forms.
    The result is returned for user review.
    """

    # All input validation occurs before browser execution.
    instruction = validate_request(request)

    task_id = str(uuid4())

    parsed_result = parse_or_reject(
        instruction,
        task_id,
    )

    # Normalize profile values.
    profile = {
        "full_name": request.full_name.strip(),
        "email": request.email.strip(),
        "skills": request.skills.strip(),
        "course": request.course.strip().lower(),
    }

    SCREENSHOT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    screenshot_path = SCREENSHOT_DIR / f"{task_id}.png"

    browser_execution_started = False

    try:
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(
                headless=True
            )

            try:
                # Isolate browser state for every task.
                context = await browser.new_context(
                    accept_downloads=False,
                    service_workers="block",
                )

                # Allow only the configured practice page.
                # Unexpected external requests are blocked.
                async def guard_route(route):
                    try:
                        target = urlsplit(route.request.url)

                        allowed = (
                            target.scheme == "http"
                            and target.hostname == ALLOWED_HOST
                            and target.port == ALLOWED_PORT
                            and target.path == ALLOWED_PATH
                            and target.username is None
                            and target.password is None
                            and target.query == ""
                            and target.fragment == ""
                        )

                    except ValueError:
                        allowed = False

                    if allowed:
                        await route.continue_()
                    else:
                        await route.abort()

                await context.route(
                    "**/*",
                    guard_route,
                )

                page = await context.new_page()

                # Close any unexpected additional pages.
                async def guard_new_page(new_page):
                    if new_page is not page:
                        await new_page.close()

                context.on(
                    "page",
                    guard_new_page,
                )

                browser_execution_started = True

                # Open only the approved practice page.
                response = await page.goto(
                    ALLOWED_URL,
                    wait_until="domcontentloaded",
                    timeout=15000,
                )

                if response is None or response.status >= 400:
                    raise RuntimeError(
                        "The practice website could not be loaded."
                    )

                # Verify the final URL after navigation.
                final_url = urlsplit(page.url)

                try:
                    final_url_allowed = (
                        final_url.scheme == "http"
                        and final_url.hostname == ALLOWED_HOST
                        and final_url.port == ALLOWED_PORT
                        and final_url.path == ALLOWED_PATH
                        and final_url.username is None
                        and final_url.password is None
                        and final_url.query == ""
                        and final_url.fragment == ""
                    )

                except ValueError:
                    final_url_allowed = False

                if not final_url_allowed:
                    raise RuntimeError(
                        "Unexpected navigation detected; "
                        "execution stopped."
                    )

                # Detect visible, enabled form fields.
                detected_fields = await detect_form_fields(page)

                if not detected_fields:
                    raise RuntimeError(
                        "No visible, enabled form fields "
                        "were detected."
                    )

                # Map profile values to detected fields.
                mapping = map_profile_to_fields(
                    detected_fields,
                    profile,
                )

                if not mapping:
                    raise RuntimeError(
                        "No supported form fields "
                        "matched the profile."
                    )

                # Fill mapped fields only.
                # Never click buttons or submit forms.
                field_verification = await fill_mapped_fields(
                    page,
                    mapping,
                )

                actual_values = {}
                actual_by_selector = {}
                verification = {}
                selector_verification = {}
                field_mapping_details = {}

                # Independently verify every mapped field.
                for selector, expected_value in mapping.items():
                    locator = page.locator(selector)

                    if await locator.count() != 1:
                        raise RuntimeError(
                            "Expected exactly one element "
                            "for a mapped field."
                        )

                    if not await locator.is_visible():
                        raise RuntimeError(
                            "A mapped field is not visible."
                        )

                    if not await locator.is_enabled():
                        raise RuntimeError(
                            "A mapped field is disabled."
                        )

                    matching_field = find_field_by_selector(
                        detected_fields,
                        selector,
                    )

                    if matching_field is None:
                        raise RuntimeError(
                            "Mapped field metadata "
                            "could not be verified."
                        )

                    profile_key = identify_profile_key(
                        matching_field
                    )

                    actual_value = await locator.input_value()

                    actual_by_selector[selector] = actual_value

                    fill_passed = bool(
                        field_verification.get(
                            selector,
                            False,
                        )
                    )

                    value_passed = (
                        actual_value == expected_value
                    )

                    selector_passed = (
                        fill_passed and value_passed
                    )

                    selector_verification[selector] = (
                        selector_passed
                    )

                    field_mapping_details[selector] = {
                        "profile_key": profile_key,
                        "tag": matching_field.get("tag"),
                        "label": matching_field.get("label"),
                        "fill_verification_passed": fill_passed,
                        "value_verification_passed": value_passed,
                        "verified": selector_passed,
                    }

                    if profile_key is not None:
                        actual_values[profile_key] = actual_value
                        verification[profile_key] = (
                            selector_passed
                        )

                # Identify fields that were not verified.
                missing_profile_fields = [
                    key
                    for key in profile
                    if (
                        key not in actual_values
                        or key not in verification
                    )
                ]

                failed_profile_fields = [
                    key
                    for key, passed in verification.items()
                    if not passed
                ]

                passed = (
                    not missing_profile_fields
                    and not failed_profile_fields
                    and len(mapping) == len(profile)
                    and all(selector_verification.values())
                )

                # Save a task-specific screenshot.
                await page.screenshot(
                    path=str(screenshot_path),
                    full_page=True,
                )

                result_status = (
                    "AWAITING_USER_REVIEW"
                    if passed
                    else "VERIFICATION_FAILED"
                )

                result = {
                    "task_id": task_id,
                    "task": instruction,
                    "status": result_status,
                    "instruction_plan": parsed_result,
                    "detected_fields": detected_fields,
                    "mapped_field_count": len(mapping),
                    "mapped_selectors": list(mapping.keys()),
                    "field_mapping_details": field_mapping_details,
                    "verification": verification,
                    "selector_verification": selector_verification,
                    "actual_values": actual_values,
                    "actual_values_by_selector": actual_by_selector,
                    "missing_profile_fields": missing_profile_fields,
                    "failed_profile_fields": failed_profile_fields,
                    "browser_execution_performed": True,
                    "submission_performed": False,
                    "screenshot": str(screenshot_path),
                    "message": (
                        "All supplied profile fields were filled "
                        "and verified. Review the result; the form "
                        "has not been submitted."
                        if passed
                        else (
                            "Verification failed. Review the field "
                            "verification results. The form has not "
                            "been submitted."
                        )
                    ),
                }

                # Do not store profile values in task history.
                record_event(
                    task_id=task_id,
                    status=result_status,
                    message="Dynamic form execution completed.",
                    details={
                        "mapped_field_count": len(mapping),
                        "verification": verification,
                        "missing_profile_fields": (
                            missing_profile_fields
                        ),
                        "failed_profile_fields": (
                            failed_profile_fields
                        ),
                        "browser_execution_performed": True,
                        "submission_performed": False,
                        "screenshot": str(screenshot_path),
                    },
                )

                return result

            finally:
                await browser.close()

    except HTTPException:
        raise

    except Exception:
        logger.exception(
            "Task %s failed during browser execution.",
            task_id,
        )

        record_event(
            task_id=task_id,
            status="FAILED",
            message="Dynamic form execution failed.",
            details={
                "browser_execution_performed": (
                    browser_execution_started
                ),
                "submission_performed": False,
            },
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "Dynamic form execution failed. "
                "Check the server logs for diagnostic information."
            ),
        )