from pathlib import Path
from playwright.sync_api import sync_playwright


def main():
    html_file = Path(__file__).with_name("practice_form.html")
    file_url = html_file.resolve().as_uri()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()

        page.goto(file_url)

        page.locator("#full_name").fill("Test Student")
        page.locator("#email").fill("student@example.com")
        page.locator("#skills").fill("Python, Java, Web Development")

        print("Name:", page.locator("#full_name").input_value())
        print("Email:", page.locator("#email").input_value())
        print("Skills:", page.locator("#skills").input_value())

        page.locator("#review").click()

        print("Practice form fields filled successfully.")
        print("No application was submitted.")

        input("Press Enter to close...")
        browser.close()


if __name__ == "__main__":
    main()