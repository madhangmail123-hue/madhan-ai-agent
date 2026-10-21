from playwright.sync_api import sync_playwright


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)

        page = browser.new_page()
        page.goto(
            "https://example.com",
            wait_until="domcontentloaded"
        )

        print("Browser opened successfully!")
        print("Page title:", page.title())
        print("Main heading:", page.locator("h1").inner_text())

        page.screenshot(
            path="first_browser_test.png",
            full_page=True
        )

        input("Press Enter to close the browser...")

        browser.close()


if __name__ == "__main__":
    main()