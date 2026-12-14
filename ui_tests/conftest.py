import logging
from pathlib import Path

import allure
import pytest
from filelock import FileLock
from playwright.sync_api import Page

from settings import PRACTICE_TEST_BASE_URL
from ui_tests.auth import authenticate, create_login_state

logger = logging.getLogger(__name__)


@pytest.fixture
def page_without_ads(page: Page) -> Page:
    # An ad slot above the controls can collapse between mouse down and drop.
    page.route(
        "https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js*",
        lambda route: route.abort(),
    )
    return page


@pytest.fixture
def opened_page(page):
    # page — вкладка, которую предоставляет pytest-playwright.
    # Открываем учебный сайт перед каждым тестом,
    # который запрашивает opened_page.
    page.goto(f"{PRACTICE_TEST_BASE_URL}/practice-test-exceptions/", wait_until="domcontentloaded")

    # Передаём подготовленную вкладку тесту.
    return page


@pytest.fixture
def logged_page(opened_page):
    # Получаем страницу через нашу готовую фикстуру opened_page.
    logger.info("1. Фикстура: перед тестом")

    # Передаём страницу тесту и приостанавливаем эту функцию.
    yield opened_page

    # pytest продолжит функцию здесь после завершения теста.
    logger.info("3. Фикстура: после теста")


@pytest.fixture
def page_with_screenshot(opened_page, output_path, worker_id):
    yield opened_page
    # Playwright derives output_path from the full test ID, including parameters.
    opened_page.screenshot(path=Path(output_path) / f"after-{worker_id}.png")


@pytest.fixture
def api_logged_in_page(page):
    authenticate(page.request)
    return page


@pytest.fixture(scope="session")
def login_data_for_tests(browser):
    return create_login_state(browser)


@pytest.fixture
def authenticated_page(new_context, login_data_for_tests):
    context = new_context(storage_state=login_data_for_tests)
    try:
        yield context.new_page()
    finally:
        context.close()


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_runtest_makereport(item):
    report = yield
    if report.when == "teardown" and item.config.getoption("--alluredir", default=None):
        file_types = {
            "playwright_screenshot": ("image/png", "png"),
            "playwright_trace": ("application/zip", "zip"),
        }
        for name, value in report.user_properties:
            if name in file_types:
                path = item.config.invocation_params.dir / str(value)
                if path.is_file():
                    mime_type, extension = file_types[name]
                    allure.attach.file(
                        str(path), name=path.name, attachment_type=mime_type, extension=extension
                    )
    return report


@pytest.fixture
def temporary_note(tmp_path):
    note_file = tmp_path / "note.txt"
    note_file.write_text("Soup", encoding="utf-8")
    logger.info("1. Файл создан")
    yield note_file

    note_file.unlink()
    logger.info("%s %s", "3. Файл удален:", not note_file.exists())


@pytest.fixture
def context_with_cleanup(browser):
    created_context = browser.new_context()
    try:
        yield created_context
    finally:
        created_context.close()
        logger.info("Фикстура закрыла контекст")


# У каждого процесса xdist своя сессия pytest.
@pytest.fixture(scope="session")
def session_data_fixture(worker_id):
    # Показываем, какой процесс выполняет подготовку.
    logger.info("%s %s", "СОЗДАНИЕ ДАННЫХ:", worker_id)

    # Эти данные получат тесты.
    return "Soup"


@pytest.fixture(scope="session")
def worker_username_fixture(worker_id):
    # Соединяем начало логина с именем воркера.
    username_text = "student_" + worker_id

    # Показываем получившийся логин.
    logger.info("%s %s", "ЛОГИН ДЛЯ ТЕСТОВ:", username_text)

    # Передаём строку тесту, запросившему фикстуру.
    return username_text


@pytest.fixture(scope="session")
def shared_data_fixture(
    worker_id,
    testrun_uid,
):
    data_folder_path = Path("shared_test_data") / testrun_uid

    data_folder_path.mkdir(
        parents=True,
        exist_ok=True,
    )
    data_file_path = data_folder_path / "shared_data.txt"
    lock_file_path = data_folder_path / "shared_data.lock"
    with FileLock(str(lock_file_path)):
        if not data_file_path.exists():
            data_file_path.write_text(
                "Soup",
                encoding="utf-8",
            )
            logger.info("%s %s", "СОЗДАН ФАЙЛ:", worker_id)
        shared_text = data_file_path.read_text(
            encoding="utf-8",
        )
        logger.info("%s %s", "ПРОЧИТАЛ ФАЙЛ", worker_id)
        return shared_text
