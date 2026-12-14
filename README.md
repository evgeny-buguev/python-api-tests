# Автотесты на Python · API, UI и SQLite

В центре проекта — отмена заказа. Тест нажимает кнопку в Chromium, проверяет ответ сервера, перезагружает страницу, запрашивает тот же заказ через API и проверяет журнал событий в SQLite. Стенд работает на компьютере, где запущен pytest. Для демонстрации внешние аккаунты не нужны.

## Быстрый старт

Понадобится Python 3.12. Создай и активируй виртуальное окружение.

| Windows PowerShell | Linux или macOS |
| --- | --- |
| `py -3.12 -m venv .venv` | `python3.12 -m venv .venv` |
| `.\.venv\Scripts\Activate.ps1` | `source .venv/bin/activate` |

```sh
python -m pip install -r requirements.txt
python -m playwright install chromium
python -m pytest -m "offline and smoke"
```

На чистой машине Linux для установки системных зависимостей браузера используй `python -m playwright install --with-deps chromium`.

| Что проверить | Команда в корне репозитория |
| --- | --- |
| Весь сценарий отмены, включая конкурентные запросы | `python -m pytest api_tests/test_order_cancellation.py ui_tests/test_order_cancellation.py` |
| Все локальные проверки в двух процессах | `python -m pytest -m offline -n 2` |
| Локальные проверки без браузера | `python -m pytest -m offline --ignore=ui_tests` |
| Только внешние сервисы | `python -m pytest -m "not offline"` |
| Полный набор | `python -m pytest` |
| Статические проверки | `ruff check .` и `ruff format --check .` |

После установки зависимостей тестам с маркером `offline` нужен только локальный сетевой интерфейс. При использовании корпоративного прокси добавь `127.0.0.1,localhost` в `NO_PROXY`.

## Как проверяется отмена заказа

[Тестовый сервис Flask](demo/orders.py) хранит состояние в SQLite. [Фикстуры](conftest.py) создают для каждого теста отдельный файл БД и сервер на свободном порту `127.0.0.1`. Сервер получает запросы от браузера и от клиента на Python. После теста pytest останавливает сервер. Файловая БД позволяет разным подключениям видеть одни и те же подтверждённые изменения.

| Риск | Как устроена проверка | Ожидаемый результат |
| --- | --- | --- |
| Страница показывает успех до записи в БД | Отмена №101, перезагрузка, независимый GET и запрос к БД | Статус `cancelled`, одна запись в журнале, №102 по-прежнему открыт |
| Два клиента отменяют один заказ | Два потока синхронизируются через `Barrier`, у каждого своя HTTP-сессия | Один ответ 200, второй 409, одна запись в журнале |
| Запись события завершилась ошибкой | Триггер SQLite отклоняет INSERT после UPDATE | HTTP 500, заказ остаётся открытым, журнал пуст |
| Другая сессия успела отменить заказ | API меняет данные, пока открыта страница | HTTP 409, страница показывает актуальный статус и блокирует кнопку |
| Заказ удалён | Строка исчезает из БД до нажатия кнопки | HTTP 404 и сообщение пользователю |
| Временный сбой сервера | Playwright подменяет только первый ответ на 500 или 503 | Кнопка снова доступна, повторный запрос действительно меняет данные |

Код проверок — [API и транзакции](api_tests/test_order_cancellation.py), [браузер](ui_tests/test_order_cancellation.py), [Page Object](ui_tests/pages/order_page.py). В браузере `expect_response` устанавливается до клика и фильтрует метод и URL. Подмена `route(..., times=1)` позволяет проверить восстановление после сбоя. Откат настоящей транзакции проверяет отдельный тест с триггером.

## Другие проверки

- [ApiClient](api_client.py) использует `requests.Session`, поддерживает таймаут для отдельного запроса и закрывает сессию при выходе из `with`. [Тесты клиента](api_tests/test_api_client.py) проверяют HTTP-ошибки, таймаут и повреждённый JSON.
- [Контракт пользователей](api_tests/test_user_contract.py) использует JSON Schema из моделей Pydantic. Валидатор схемы собирает пути всех ошибок. Python-валидаторы дополнительно проверяют диапазон координат. [Сетевые тесты](test_api_users.py) сравнивают карточки со списком и проверяют Bearer-токен в отдельной сессии без cookies от входа.
- [SQL](test_db.py) проверяет внешние ключи, каскадное удаление, откат, LEFT JOIN, HAVING и выбор последнего заказа через ROW_NUMBER при совпадающих датах.
- [Авторизация](ui_tests/test_28_login_full_flow.py) проверяет POST, редирект и сообщение. Сохранённый `storage_state` используется в отдельных контекстах. Для выхода выполняется новый вход, чтобы сохранить сессию остальных тестов.
- [Перетаскивание](ui_tests/test_39_drag_and_drop.py) и [наведение](ui_tests/test_40_hover.py) используют фикстуру `page_without_ads`. Она блокирует только загрузчик рекламы, который сдвигал элементы под курсором. События мыши и обработчики страницы остаются настоящими.

Остальные примеры работают с публичными учебными сайтами. Их доступность и данные могут меняться. JSONPlaceholder имитирует запись, поэтому сохранение изменений проверяется на локальном стенде. Адреса и демонстрационные аккаунты находятся в `.env.example`. Для переопределения настроек используй `.env` или переменные окружения. Переменные окружения имеют приоритет. Используй только учебные данные, так как trace может содержать сетевые запросы и cookies.

## Диагностика и CI

```sh
python -m pytest --alluredir=allure-results --clean-alluredir --tracing=retain-on-failure --screenshot=only-on-failure
allure generate allure-results --clean -o allure-report
allure open allure-report
```

Для двух последних команд нужны Allure CLI и Java. Скриншоты и trace упавших браузерных тестов сохраняются в `test-results/` и прикрепляются к результатам Allure. Открыть запись можно командой `python -m playwright show-trace путь/к/trace.zip`.

GitHub Actions запускает [API и SQLite](.github/workflows/tests.yml) и [UI в Chromium](.github/workflows/ui-tests.yml) для pull request в `master` и push в `master`. В Artifacts доступны JUnit XML, результаты и HTML-отчёт Allure, а также сохранённые материалы Playwright.

## Docker

```sh
docker build -t python-api-tests .
docker run --init --ipc=host --name qa-autotests python-api-tests
docker cp qa-autotests:/app/allure-results ./allure-results
docker cp qa-autotests:/app/report.xml ./report.xml
```

Для проверки только локальных сценариев в готовом образе выполни `docker run --rm --init --network=none --ipc=host python-api-tests python -m pytest -m offline`.
