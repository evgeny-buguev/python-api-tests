from playwright.sync_api import expect

from settings import EXPANDTESTING_USERNAME
from ui_tests.pages.base_page import BasePage


def test_logout(api_logged_in_page):
    # Logout can invalidate the server session. Keep the cached login for read-only tests.
    secure_page = BasePage(api_logged_in_page)
    secure_page.open("/secure")
    expect(
        api_logged_in_page.get_by_text(f"Hi, {EXPANDTESTING_USERNAME}!", exact=True)
    ).to_be_visible()

    api_logged_in_page.get_by_text("Logout", exact=True).click()
    expect(api_logged_in_page).to_have_url(secure_page.url("/login"))

    secure_page.open("/secure")
    expect(api_logged_in_page).to_have_url(secure_page.url("/login"))
