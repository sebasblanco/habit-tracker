"""Storage layer for the habit tracker.

Uses Postgres (via DATABASE_URL) when set, otherwise falls back to a local
SQLite file for development. Render's free web-service filesystem is wiped
on every redeploy/restart, so production MUST set DATABASE_URL to an
external Postgres instance (e.g. Supabase/Neon free tier) or check-in
history will be lost.
"""
import os
import sqlite3
from contextlib import contextmanager
from datetime import date

DATABASE_URL = os.environ.get("DATABASE_URL")
USE_POSTGRES = bool(DATABASE_URL)

if USE_POSTGRES:
    import psycopg2
    import psycopg2.extras

    # Render/Supabase sometimes hand out "postgres://" — psycopg2 wants either.
    _dsn = DATABASE_URL

    @contextmanager
    def get_conn():
        conn = psycopg2.connect(_dsn)
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    PLACEHOLDER = "%s"
else:
    DB_PATH = os.path.join(os.path.dirname(__file__), "habits.db")

    @contextmanager
    def get_conn():
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    PLACEHOLDER = "?"


def init_db():
    with get_conn() as conn:
        cur = conn.cursor()
        if USE_POSTGRES:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS items (
                    id SERIAL PRIMARY KEY,
                    name TEXT NOT NULL,
                    created_date DATE NOT NULL,
                    sort_order INTEGER NOT NULL DEFAULT 0
                )
                """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS checkins (
                    id SERIAL PRIMARY KEY,
                    item_id INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE,
                    checkin_date DATE NOT NULL,
                    UNIQUE(item_id, checkin_date)
                )
                """
            )
        else:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    created_date TEXT NOT NULL,
                    sort_order INTEGER NOT NULL DEFAULT 0
                )
                """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS checkins (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    item_id INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE,
                    checkin_date TEXT NOT NULL,
                    UNIQUE(item_id, checkin_date)
                )
                """
            )


def _row_to_dict(cur, row):
    cols = [c.name if USE_POSTGRES else c[0] for c in cur.description]
    return dict(zip(cols, row))


def list_items():
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, name, created_date, sort_order FROM items ORDER BY sort_order, id")
        rows = cur.fetchall()
        items = [_row_to_dict(cur, r) for r in rows]

        today = date.today().isoformat()
        for item in items:
            created = str(item["created_date"])
            days_on_list = (date.today() - _parse(created)).days + 1
            cur.execute(
                f"SELECT COUNT(*) FROM checkins WHERE item_id = {PLACEHOLDER}",
                (item["id"],),
            )
            checked_days = cur.fetchone()[0]
            cur.execute(
                f"SELECT 1 FROM checkins WHERE item_id = {PLACEHOLDER} AND checkin_date = {PLACEHOLDER}",
                (item["id"], today),
            )
            item["checked_today"] = cur.fetchone() is not None
            item["days_on_list"] = days_on_list
            item["checked_days"] = checked_days
            item["percentage"] = round(100 * checked_days / days_on_list) if days_on_list > 0 else 0
            item["created_date"] = created
        return items


def _parse(d):
    y, m, day = str(d)[:10].split("-")
    return date(int(y), int(m), int(day))


def create_item(name):
    today = date.today().isoformat()
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(f"SELECT COALESCE(MAX(sort_order), -1) + 1 FROM items")
        next_order = cur.fetchone()[0]
        cur.execute(
            f"INSERT INTO items (name, created_date, sort_order) VALUES ({PLACEHOLDER}, {PLACEHOLDER}, {PLACEHOLDER})",
            (name, today, next_order),
        )


def delete_item(item_id):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(f"DELETE FROM checkins WHERE item_id = {PLACEHOLDER}", (item_id,))
        cur.execute(f"DELETE FROM items WHERE id = {PLACEHOLDER}", (item_id,))


def toggle_today(item_id):
    today = date.today().isoformat()
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            f"SELECT 1 FROM checkins WHERE item_id = {PLACEHOLDER} AND checkin_date = {PLACEHOLDER}",
            (item_id, today),
        )
        exists = cur.fetchone() is not None
        if exists:
            cur.execute(
                f"DELETE FROM checkins WHERE item_id = {PLACEHOLDER} AND checkin_date = {PLACEHOLDER}",
                (item_id, today),
            )
        else:
            cur.execute(
                f"INSERT INTO checkins (item_id, checkin_date) VALUES ({PLACEHOLDER}, {PLACEHOLDER})",
                (item_id, today),
            )


def item_history(item_id, days=84):
    """Returns the set of ISO date strings checked within the last `days` days."""
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            f"SELECT checkin_date FROM checkins WHERE item_id = {PLACEHOLDER} ORDER BY checkin_date DESC LIMIT {PLACEHOLDER}",
            (item_id, days),
        )
        return {str(r[0])[:10] for r in cur.fetchall()}
