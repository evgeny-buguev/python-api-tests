import sqlite3
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path
from threading import Thread

import pytest
from werkzeug.serving import make_server

from api_client import ApiClient
from demo.orders import create_app
from settings import (
    DUMMYJSON_BASE_URL,
    DUMMYJSON_PASSWORD,
    DUMMYJSON_USERNAME,
    JSONPLACEHOLDER_BASE_URL,
)


@pytest.fixture(scope="session")
def base_url() -> str:
    return JSONPLACEHOLDER_BASE_URL


@pytest.fixture
def api_client(base_url: str) -> Iterator[ApiClient]:
    with ApiClient(base_url) as client:
        yield client


@pytest.fixture
def dummyjson_client() -> Iterator[ApiClient]:
    with ApiClient(DUMMYJSON_BASE_URL) as client:
        yield client


@pytest.fixture
def payload() -> dict[str, str | int]:
    return {
        "title": "Проверяем POST через pytest",
        "body": "Проверяем тело новой записи",
        "userId": 1,
    }


@pytest.fixture
def auth_token() -> str:
    # Keep login cookies out of the client used for the Bearer request.
    with ApiClient(DUMMYJSON_BASE_URL) as login_client:
        response = login_client.post(
            "/auth/login", json={"username": DUMMYJSON_USERNAME, "password": DUMMYJSON_PASSWORD}
        )
    assert response.status_code == 200, "Не удалось получить токен DummyJSON"
    token = response.json()["accessToken"]
    assert isinstance(token, str) and token.strip(), "Пустой токен DummyJSON"
    return token


@pytest.fixture
def db() -> Iterator[sqlite3.Connection]:
    connection = sqlite3.connect(":memory:")
    try:
        connection.executescript("""
            PRAGMA foreign_keys = ON;
            CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
            CREATE TABLE orders (
                id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                created_at TEXT NOT NULL,
                amount INTEGER NOT NULL CHECK(amount > 0)
            );
        """)
        yield connection
    finally:
        connection.close()


@pytest.fixture
def order_db(tmp_path: Path) -> Path:
    # Each test has its own file. Different HTTP requests open different connections.
    path = tmp_path / "orders.sqlite"
    with closing(sqlite3.connect(path)) as connection:
        connection.executescript("""
            PRAGMA foreign_keys = ON;
            CREATE TABLE orders (
                id INTEGER PRIMARY KEY,
                status TEXT NOT NULL CHECK (status IN ('open', 'cancelled'))
            );
            CREATE TABLE order_events (
                order_id INTEGER NOT NULL REFERENCES orders(id),
                event TEXT NOT NULL
            );
            INSERT INTO orders VALUES (101, 'open'), (102, 'open');
        """)
    return path


@pytest.fixture
def orders_url(order_db: Path) -> Iterator[str]:
    with make_server("127.0.0.1", 0, create_app(order_db), threaded=True) as server:
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05})
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join()
