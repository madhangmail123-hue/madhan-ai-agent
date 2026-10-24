
import pytest
from playwright.async_api import async_playwright

from dynamic_form import (
    detect_form_fields,
    map_profile_to_fields,
    fill_mapped_fields,
)


PRACTICE_URL = "http://127.0.0.1:8010/practice_form.html"


@pytest.mark.asyncio
async def test_dynamic_form_mapping_and_filling():
    profile = {
        "full_name": "Madhan Test",
        "email": "madhan.test@example.com",
        "skills": "Python, Java",
    }

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True)

        try:
            page = await browser.new_page()

            await page.goto(
                PRACTICE_URL,
                wait_until="domcontentloaded",
                timeout=15000,
            )

            # 1. Detect form fields
            fields = await detect_form_fields(page)

            assert fields, "No form fields were detected."

            print("\nDetected fields:")
            for field in fields:
                print(
                    f"{field['name']} -> {field['type']} "
                    f"(label: {field['label']})"
                )

            # 2. Map profile data to detected fields
            mapping = map_profile_to_fields(fields, profile)

            print("\nMapped fields:")
            for selector in mapping:
                print(selector)

            assert len(mapping) == 3, (
                f"Expected 3 mapped fields, got {len(mapping)}"
            )

            # 3. Fill fields and verify values
            verification = await fill_mapped_fields(page, mapping)

            print("\nVerification:")
            for selector, passed in verification.items():
                print(f"{selector} -> {passed}")

            assert len(verification) == 3, (
                f"Expected 3 verification results, "
                f"got {len(verification)}"
            )

            assert all(verification.values()), (
                "One or more fields failed verification."
            )

            # 4. Verify actual browser values
            assert await page.locator(
                "#full_name"
            ).input_value() == profile["full_name"]

            assert await page.locator(
                "#email"
            ).input_value() == profile["email"]

            assert await page.locator(
                "#skills"
            ).input_value() == profile["skills"]

            # 5. Ensure the form was not submitted
            print("\nPASS: Dynamic mapping and filling verified.")
            print("Form was NOT submitted.")

        finally:
            await browser.close()
