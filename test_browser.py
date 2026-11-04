from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

PRACTICE_URL = "http://127.0.0.1:8010/practice_form.html"
SCREENSHOT_PATH = Path(__file__).resolve().parent / "data" / "first_browser_test.png"


def test_browser_opens_practice_website():
    SCREENSHOT_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        try:
            page = browser.new_page()

            response = page.goto(
                PRACTICE_URL,
                wait_until="domcontentloaded",
                timeout=15000,
            )

            assert response is not None, "Website did not return a response."
            assert response.status == 200, (
                f"Website returned HTTP {response.status}"
            )

            assert page.title(), "Page title is empty."
            assert page.locator("h1").count() > 0, (
                "Main heading (h1) was not found."
            )

            heading = page.locator("h1").first.inner_text()

            page.screenshot(
                path=str(SCREENSHOT_PATH),
                full_page=False,
                animations="disabled",
                timeout=10000,
            )

            print("\nBrowser opened successfully!")
            print("Page title:", page.title())
            print("Main heading:", heading)
            print("Screenshot saved to:", SCREENSHOT_PATH)
            print("Form was NOT submitted.")

        finally:
            browser.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])