import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from threading import Barrier

import pytest

from api_client import ApiClient

pytestmark = pytest.mark.offline


def test_missing_order_does_not_create_an_event(orders_url, order_db):
    with ApiClient(orders_url) as client:
        response = client.post("/api/orders/999/cancel")
    assert response.status_code == 404
    assert response.json() == {"error": "not_found"}
    with closing(sqlite3.connect(order_db)) as db:
        assert db.execute("SELECT COUNT(*) FROM order_events").fetchone() == (0,)


def test_concurrent_cancellations_record_one_event(orders_url, order_db):
    ready = Barrier(2, timeout=5)

    def cancel():
        with ApiClient(orders_url) as client:
            ready.wait()
            return client.post("/api/orders/101/cancel")

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(cancel) for _ in range(2)]
        responses = sorted((future.result() for future in futures), key=lambda r: r.status_code)

    assert [r.status_code for r in responses] == [200, 409]
    assert responses[0].json() == {"id": 101, "status": "cancelled"}
    assert responses[1].json() == {"error": "already_cancelled"}
    with closing(sqlite3.connect(order_db)) as db:
        assert db.execute("SELECT order_id, event FROM order_events").fetchall() == [
            (101, "cancelled")
        ]
        assert db.execute("SELECT id, status FROM orders ORDER BY id").fetchall() == [
            (101, "cancelled"),
            (102, "open"),
        ]


def test_event_write_failure_rolls_back_order(orders_url, order_db):
    with closing(sqlite3.connect(order_db)) as db:
        db.execute("""
            CREATE TRIGGER reject_event BEFORE INSERT ON order_events
            BEGIN SELECT RAISE(ABORT, 'event storage unavailable'); END
        """)

    with ApiClient(orders_url) as client:
        response = client.post("/api/orders/101/cancel")
        assert response.status_code == 500
        order = client.get("/api/orders/101")
        assert order.status_code == 200
        assert order.json() == {"id": 101, "status": "open"}

    with closing(sqlite3.connect(order_db)) as db:
        assert db.execute("SELECT COUNT(*) FROM order_events").fetchone() == (0,)
