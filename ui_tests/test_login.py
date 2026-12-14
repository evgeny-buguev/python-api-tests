import pytest
from playwright.sync_api import expect

from settings import PRACTICE_TEST_BASE_URL, PRACTICE_TEST_PASSWORD, PRACTICE_TEST_USERNAME


def test_successful_login(page):
    # Открываем новую учебную форму входа.
    page.goto(f"{PRACTICE_TEST_BASE_URL}/practice-test-login/", wait_until="domcontentloaded")

    # Находим поля по подписям на странице.
    username_input = page.get_by_label("Username", exact=True)
    password_input = page.get_by_label("Password", exact=True)

    # Вводим правильные учебные данные этого сайта.
    username_input.fill(PRACTICE_TEST_USERNAME)
    password_input.fill(PRACTICE_TEST_PASSWORD)

    # Здесь кнопка называется Submit — «Отправить».
    login_button = page.get_by_role("button", name="Submit", exact=True)
    login_button.click()

    # Проверяем переход на страницу успешного входа.
    expect(page).to_have_url(f"{PRACTICE_TEST_BASE_URL}/logged-in-successfully/")

    # Проверяем видимый заголовок «Вход выполнен успешно».
    success_heading = page.get_by_role("heading", name="Logged In Successfully", exact=True)
    expect(success_heading).to_be_visible()
    logout_link = page.get_by_role("link", name="Log out", exact=True)
    logout_link.click()
    expect(page).to_have_url(f"{PRACTICE_TEST_BASE_URL}/practice-test-login/")
    expect(username_input).to_be_visible()
    expect(password_input).to_be_visible()


@pytest.mark.parametrize(
    "invalid_field, expected_error",
    [
        ("password", "Your password is invalid!"),
        ("username", "Your username is invalid!"),
    ],
    ids=["wrong-password", "wrong-username"],
)
def test_invalid_login(page, invalid_field, expected_error):
    # Avoid putting the configured password in pytest IDs, JUnit and Allure parameters.
    username = "incorrectUser" if invalid_field == "username" else PRACTICE_TEST_USERNAME
    password = "IncorrectPassword" if invalid_field == "password" else PRACTICE_TEST_PASSWORD
    page.goto(f"{PRACTICE_TEST_BASE_URL}/practice-test-login/", wait_until="domcontentloaded")
    username_input = page.get_by_label("Username", exact=True)
    password_input = page.get_by_label("Password", exact=True)

    # Берём логин и пароль из текущего набора данных.
    username_input.fill(username)
    password_input.fill(password)

    login_button = page.get_by_role("button", name="Submit", exact=True)
    login_button.click()
    error_message = page.locator("#error")

    expect(error_message).to_be_visible()

    expect(error_message).to_have_text(expected_error)
