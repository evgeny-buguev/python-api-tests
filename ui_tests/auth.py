import allure
from playwright.sync_api import APIRequestContext, Browser, StorageState

from settings import EXPANDTESTING_BASE_URL, EXPANDTESTING_PASSWORD, EXPANDTESTING_USERNAME


def authenticate(request: APIRequestContext) -> None:
    with allure.step("Sign in through the practice site's API"):
        response = request.post(
            f"{EXPANDTESTING_BASE_URL}/authenticate",
            form={"username": EXPANDTESTING_USERNAME, "password": EXPANDTESTING_PASSWORD},
            max_redirects=0,
        )
        assert response.status == 302, "Сервис авторизации не перенаправил запрос"
        assert response.headers.get("location") == "/secure"


def create_login_state(browser: Browser) -> StorageState:
    with browser.new_context() as context:
        authenticate(context.request)
        return context.storage_state()
