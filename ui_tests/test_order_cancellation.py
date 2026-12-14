import sqlite3
from contextlib import closing

import pytest
from playwright.sync_api import expect

from api_client import ApiClient
from ui_tests.pages.order_page import OrderPage

pytestmark = pytest.mark.offline


@pytest.fixture
def order(page, orders_url):
    view = OrderPage(page, orders_url, order_id=101)
    view.open_order()
    expect(view.status).to_have_text("open")
    return view


@pytest.mark.smoke
def test_cancel_persists_across_ui_api_and_database(order, orders_url, order_db):
    response = order.cancel()
    assert response.status == 200
    expect(order.status).to_have_text("cancelled")
    expect(order.cancel_button).to_be_disabled()
    order.page.reload()
    expect(order.status).to_have_text("cancelled")
    expect(order.cancel_button).to_be_disabled()

    with ApiClient(orders_url) as client:
        details = client.get("/api/orders/101")
        assert details.status_code == 200
        assert details.json() == {"id": 101, "status": "cancelled"}

    with closing(sqlite3.connect(order_db)) as db:
        assert db.execute("SELECT order_id, event FROM order_events").fetchall() == [
            (101, "cancelled")
        ]
        assert db.execute("SELECT status FROM orders WHERE id = 102").fetchone() == ("open",)


def test_order_cancelled_in_another_session(order, orders_url):
    with ApiClient(orders_url) as client:
        assert client.post("/api/orders/101/cancel").status_code == 200

    response = order.cancel()
    assert response.status == 409
    expect(order.status).to_have_text("cancelled")
    expect(order.alert).to_have_text("Order already cancelled.")
    expect(order.cancel_button).to_be_disabled()


@pytest.mark.parametrize("status", [500, 503])
def test_transient_failure_allows_a_real_retry(order, order_db, status):
    order.page.route(
        order.cancel_url,
        lambda route: route.fulfill(status=status, json={"error": "unavailable"}),
        times=1,
    )
    assert order.cancel().status == status
    expect(order.alert).to_have_text("Could not cancel. Try again.")
    expect(order.status).to_have_text("open")
    expect(order.cancel_button).to_be_enabled()
    with closing(sqlite3.connect(order_db)) as db:
        assert db.execute("SELECT COUNT(*) FROM order_events").fetchone() == (0,)

    assert order.cancel().status == 200
    expect(order.alert).to_be_empty()
    expect(order.status).to_have_text("cancelled")
    expect(order.cancel_button).to_be_disabled()


def test_deleted_order_cannot_be_cancelled(order, order_db):
    with closing(sqlite3.connect(order_db)) as db, db:
        db.execute("DELETE FROM orders WHERE id = 101")

    assert order.cancel().status == 404
    expect(order.alert).to_have_text("Order not found.")
    expect(order.cancel_button).to_be_disabled()
