import sqlite3

import pytest

pytestmark = pytest.mark.offline


@pytest.fixture
def customers(db):
    db.executemany("INSERT INTO users VALUES (?, ?)", [(1, "Ivan"), (2, "Anna"), (3, "Oleg")])
    db.executemany(
        "INSERT INTO orders VALUES (?, ?, ?, ?)",
        [
            (101, 1, "2026-01-15", 200),
            (102, 1, "2026-01-15", 300),
            (103, 1, "2026-01-14", 100),
            (104, 2, "2026-01-12", 900),
        ],
    )
    db.commit()
    return db


def test_read_user(customers):
    row = customers.execute("SELECT name FROM users WHERE id = ?", (1,)).fetchone()
    assert row == ("Ivan",)


def test_update_only_selected_user(customers):
    customers.execute("UPDATE users SET name = ? WHERE id = ?", ("Petr", 1))
    assert customers.execute("SELECT id, name FROM users ORDER BY id").fetchall() == [
        (1, "Petr"),
        (2, "Anna"),
        (3, "Oleg"),
    ]


def test_order_owner(customers):
    row = customers.execute(
        "SELECT o.id, u.name FROM orders o JOIN users u ON o.user_id = u.id WHERE o.id = ?",
        (104,),
    ).fetchone()
    assert row == (104, "Anna")


def test_counts_include_customers_with_no_orders(customers):
    rows = customers.execute("""
        SELECT u.name, COUNT(o.id)
        FROM users u LEFT JOIN orders o ON o.user_id = u.id
        GROUP BY u.id, u.name ORDER BY u.id
    """).fetchall()
    assert rows == [("Ivan", 3), ("Anna", 1), ("Oleg", 0)]


def test_latest_order_breaks_ties_by_id(customers):
    rows = customers.execute("""
        WITH ranked AS (
            SELECT user_id, id, ROW_NUMBER() OVER (
                PARTITION BY user_id ORDER BY created_at DESC, id DESC
            ) AS rn
            FROM orders
        )
        SELECT user_id, id FROM ranked WHERE rn = 1 ORDER BY user_id
    """).fetchall()
    assert rows == [(1, 102), (2, 104)]


def test_filter_repeat_customers_before_sorting(customers):
    customers.executemany(
        "INSERT INTO orders VALUES (?, ?, ?, ?)",
        [(105, 3, "2026-01-17", 400), (106, 3, "2026-01-18", 300)],
    )
    rows = customers.execute("""
        SELECT user_id, SUM(amount) FROM orders
        GROUP BY user_id HAVING COUNT(*) >= 2
        ORDER BY SUM(amount) DESC, user_id
    """).fetchall()
    assert rows == [(3, 700), (1, 600)]


def test_import_detects_unknown_customers(customers):
    rows = customers.execute("""
        WITH imported(id, user_id) AS (VALUES (105, 9), (106, 2))
        SELECT i.id FROM imported i LEFT JOIN users u ON i.user_id = u.id
        WHERE u.id IS NULL
    """).fetchall()
    assert rows == [(105,)]


def test_foreign_key_error_rolls_back_entire_transaction(customers):
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        with customers:
            customers.execute("UPDATE users SET name = 'Petr' WHERE id = 1")
            customers.execute("INSERT INTO orders VALUES (105, 9, '2026-01-16', 100)")
    assert customers.execute("SELECT name FROM users WHERE id = 1").fetchone() == ("Ivan",)
    assert customers.execute("SELECT COUNT(*) FROM orders").fetchone() == (4,)


def test_delete_cascades_only_to_selected_users_orders(customers):
    customers.execute("DELETE FROM users WHERE id = ?", (1,))
    assert customers.execute("SELECT id FROM users ORDER BY id").fetchall() == [(2,), (3,)]
    assert customers.execute("SELECT id FROM orders").fetchall() == [(104,)]
