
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

            # 3. Fill fields and verify their values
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

            # 4. Independently verify actual browser values
            assert await page.locator(
                "#applicant_name"
            ).input_value() == profile["full_name"]

            assert await page.locator(
                "#contact_email"
            ).input_value() == profile["email"]

            assert await page.locator(
                "#technical_skills"
            ).input_value() == profile["skills"]

            # 5. Confirm the form is still visible
            assert await page.locator(
                "#applicant_name"
            ).is_visible()

            print(
                "\nAll mapped fields were filled "
                "and verified successfully!"
            )
            print("Form submission was not performed.")

        finally:
            await browser.close()
@pytest.mark.asyncio
async def test_mapping_uses_visible_labels_with_generic_ids():
    html = """
    <!DOCTYPE html>
    <html>
    <body>
        <form>
            <label for="field_1">Applicant Name</label>
            <input id="field_1" name="input_abc" type="text">

            <label for="field_2">Contact Email</label>
            <input id="field_2" name="input_def" type="email">

            <label for="field_3">Technical Skills</label>
            <textarea id="field_3" name="input_ghi"></textarea>
        </form>
    </body>
    </html>
    """

    profile = {
        "full_name": "Madhan Test",
        "email": "madhan.test@example.com",
        "skills": "Python, Java",
    }

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True)

        try:
            page = await browser.new_page()
            await page.set_content(html)

            fields = await detect_form_fields(page)
            mapping = map_profile_to_fields(fields, profile)

            print("\nGeneric-ID mapping:")
            for selector in mapping:
                print(selector)

            assert len(mapping) == 3, (
                f"Expected 3 mapped fields, got {len(mapping)}"
            )

            verification = await fill_mapped_fields(page, mapping)

            assert all(verification.values()), (
                f"Verification failed: {verification}"
            )

            assert await page.locator("#field_1").input_value() == (
                profile["full_name"]
            )
            assert await page.locator("#field_2").input_value() == (
                profile["email"]
            )
            assert await page.locator("#field_3").input_value() == (
                profile["skills"]
            )

            print("Generic-ID label-mapping test passed!")

        finally:
            await browser.close()
@pytest.mark.asyncio
async def test_course_dropdown_mapping_and_selection():
    html = """
    <!DOCTYPE html>
    <html>
    <body>
        <form>
            <label for="course_field">Course Interested In</label>
            <select id="course_field" name="selection_xyz">
                <option value="">Choose a course</option>
                <option value="python">Python</option>
                <option value="java">Java</option>
                <option value="web-development">Web Development</option>
            </select>
        </form>
    </body>
    </html>
    """

    profile = {
        "course": "python",
    }

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True)

        try:
            page = await browser.new_page()
            await page.set_content(html)

            fields = await detect_form_fields(page)
            mapping = map_profile_to_fields(fields, profile)

            print("\nCourse dropdown mapping:")
            for selector in mapping:
                print(selector)

            assert len(mapping) == 1, (
                f"Expected 1 mapped field, got {len(mapping)}"
            )

            verification = await fill_mapped_fields(page, mapping)

            assert all(verification.values()), (
                f"Course selection verification failed: {verification}"
            )

            selected_value = await page.locator(
                "#course_field"
            ).input_value()

            assert selected_value == "python", (
                f"Expected 'python', got {selected_value!r}"
            )

            print("Course dropdown selection verified successfully!")

        finally:
            await browser.close()
def test_mapping_resolves_selector_conflicts_using_alternatives():
    fields = [
        {
            "tag": "input",
            "type": "text",
            "id": "shared_field",
            "name": "shared",
            "label": "Full Name",
            "placeholder": "Email Address",
        },
        {
            "tag": "input",
            "type": "text",
            "id": "name_alt",
            "name": "name_alt",
            "label": "Name",
            "placeholder": "",
        },
        {
            "tag": "input",
            "type": "email",
            "id": "email_alt",
            "name": "email_alt",
            "label": "Email Details",
            "placeholder": "",
        },
    ]

    profile = {
        "full_name": "Madhan Test",
        "email": "madhan.test@example.com",
    }

    mapping = map_profile_to_fields(fields, profile)

    assert mapping == {
        '[id="shared_field"]': "madhan.test@example.com",
        '[id="name_alt"]': "Madhan Test",
    }

    assert len(mapping) == 2

    print("Alternative field matching test passed!")