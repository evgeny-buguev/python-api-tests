"""Small local system under test. The browser and API use the same persisted orders."""

import sqlite3
from contextlib import closing
from pathlib import Path

from flask import Flask, abort, jsonify, render_template


def create_app(database: Path) -> Flask:
    app = Flask(__name__)

    def find_order(order_id: int) -> dict | None:
        with closing(sqlite3.connect(database)) as db:
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT id, status FROM orders WHERE id = ?", (order_id,)).fetchone()
            return dict(row) if row else None

    @app.get("/orders/<int:order_id>")
    def order_page(order_id: int):
        order = find_order(order_id)
        if order is None:
            abort(404)
        return render_template("order.html", order=order)

    @app.get("/api/orders/<int:order_id>")
    def order_details(order_id: int):
        order = find_order(order_id)
        if order is None:
            return jsonify(error="not_found"), 404
        return jsonify(order)

    @app.post("/api/orders/<int:order_id>/cancel")
    def cancel(order_id: int):
        with closing(sqlite3.connect(database)) as db:
            db.execute("PRAGMA foreign_keys = ON")
            # Check the previous state in the write itself. Two clients cannot both win.
            with db:
                updated = db.execute(
                    "UPDATE orders SET status = 'cancelled' WHERE id = ? AND status = 'open'",
                    (order_id,),
                )
                if not updated.rowcount:
                    if db.execute("SELECT 1 FROM orders WHERE id = ?", (order_id,)).fetchone():
                        return jsonify(error="already_cancelled"), 409
                    return jsonify(error="not_found"), 404

                db.execute(
                    "INSERT INTO order_events(order_id, event) VALUES (?, 'cancelled')",
                    (order_id,),
                )
        return jsonify(id=order_id, status="cancelled")

    return app
