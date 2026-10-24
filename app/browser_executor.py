from pathlib import Path
from urllib.parse import urlsplit
from typing import Any

from playwright.async_api import async_playwright

from dynamic_form import (
    detect_form_fields,
    map_profile_to_fields,
    fill_mapped_fields,
)


async def execute_local_form(
    url: str,
    allowed_host: str,
    allowed_port: int,
    allowed_path: str,
    profile: dict[str, str],
    screenshot_path: str | Path,
) -> dict[str, Any]:
    """
    Execute the existing local practice-form workflow.

    This executor:
    - Restricts navigation to the configured local practice page.
    - Detects and fills supported fields.
    - Verifies the filled values.
    - Saves a screenshot.
    - Never submits the form.
    """

    target = urlsplit(url)

    if not (
        target.scheme == "http"
        and target.hostname == allowed_host
        and target.port == allowed_port
        and target.path == allowed_path
        and not target.username
        and not target.password
        and not target.query
        and not target.fragment
    ):
        raise ValueError("URL is outside the permitted practice page.")

    screenshot = Path(screenshot_path)
    screenshot.parent.mkdir(parents=True, exist_ok=True)

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True)

        try:
            context = await browser.new_context(
                accept_downloads=False,
                service_workers="block",
            )

            async def guard_route(route):
                request_url = urlsplit(route.request.url)

                permitted = (
                    request_url.scheme in {"http", "https"}
                    and request_url.hostname == allowed_host
                    and request_url.port == allowed_port
                )

                if permitted:
                    await route.continue_()
                else:
                    await route.abort()

            await context.route("**/*", guard_route)

            page = await context.new_page()

            response = await page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=15000,
            )

            if response is None or response.status >= 400:
                raise RuntimeError(
                    "The practice website could not be loaded."
                )

            final_url = urlsplit(page.url)

            if not (
                final_url.scheme == "http"
                and final_url.hostname == allowed_host
                and final_url.port == allowed_port
                and final_url.path == allowed_path
                and not final_url.query
                and not final_url.fragment
            ):
                raise RuntimeError(
                    "Unexpected navigation detected."
                )

            detected_fields = await detect_form_fields(page)

            if not detected_fields:
                raise RuntimeError(
                    "No supported visible form fields were detected."
                )

            mapping = map_profile_to_fields(
                detected_fields,
                profile,
            )

            if not mapping:
                raise RuntimeError(
                    "No supported profile fields matched the page."
                )

            fill_checks = await fill_mapped_fields(
                page,
                mapping,
            )

            field_results = {}
            all_passed = True

            for selector, expected_value in mapping.items():
                locator = page.locator(selector)

                if await locator.count() != 1:
                    actual_value = None
                    passed = False
                else:
                    tag = await locator.evaluate(
                        "element => element.tagName.toLowerCase()"
                    )

                    if tag == "select":
                        actual_value = await locator.locator(
                            "option:checked"
                        ).evaluate_all(
                            "options => options.map(option => option.value)"
                        )

                        actual_labels = await locator.locator(
                            "option:checked"
                        ).evaluate_all(
                            "options => options.map(option => option.label.trim())"
                        )

                        passed = (
                            fill_checks.get(selector, False)
                            and (
                                expected_value in actual_value
                                or expected_value.strip() in actual_labels
                            )
                        )
                    else:
                        actual_value = await locator.input_value()
                        passed = (
                            fill_checks.get(selector, False)
                            and actual_value == expected_value
                        )

                field_results[selector] = {
                    "verified": bool(passed),
                    "actual_value": actual_value,
                }

                if not passed:
                    all_passed = False

            await page.screenshot(
                path=str(screenshot),
                full_page=True,
            )

            return {
                "status": (
                    "AWAITING_USER_REVIEW"
                    if all_passed
                    else "VERIFICATION_FAILED"
                ),
                "detected_fields": detected_fields,
                "mapped_field_count": len(mapping),
                "field_results": field_results,
                "verification_passed": all_passed,
                "screenshot": str(screenshot),
                "submission_performed": False,
            }

        finally:
            await browser.close()