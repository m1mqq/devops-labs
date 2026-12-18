"""Student Deadlines API: невеликий REST-сервіс для обліку навчальних завдань.

Якщо задана змінна DATABASE_URL, дані зберігаються в PostgreSQL,
інакше (локальний запуск без контейнерів) використовується файл SQLite.
"""
import os
import sqlite3
import time

from flask import Flask, jsonify, request

app = Flask(__name__)
app.json.ensure_ascii = False  # кирилиця в JSON без u-кодів

DATABASE_URL = os.environ.get("DATABASE_URL")
SQLITE_PATH = os.environ.get("SQLITE_PATH", "deadlines.db")
USE_PG = bool(DATABASE_URL)

if USE_PG:
    import psycopg2
    import psycopg2.extras

PH = "%s" if USE_PG else "?"


def connect():
    if USE_PG:
        return psycopg2.connect(DATABASE_URL)
    conn = sqlite3.connect(SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def rows(cur):
    if USE_PG:
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]
    return [dict(r) for r in cur.fetchall()]


def init_db(retries=30, delay=2):
    """Створює таблицю; чекає, поки СУБД у контейнері стане доступною."""
    ddl = (
        "CREATE TABLE IF NOT EXISTS deadlines ("
        + ("id SERIAL PRIMARY KEY" if USE_PG else "id INTEGER PRIMARY KEY AUTOINCREMENT")
        + ", subject TEXT NOT NULL, title TEXT NOT NULL, due TEXT, done BOOLEAN DEFAULT FALSE)"
    )
    for attempt in range(1, retries + 1):
        try:
            with connect() as conn:
                cur = conn.cursor()
                cur.execute(ddl)
            return
        except Exception as exc:  # СУБД ще стартує
            print(f"DB not ready ({attempt}/{retries}): {exc}", flush=True)
            time.sleep(delay)
    raise RuntimeError("database is unavailable")


@app.get("/health")
def health():
    try:
        with connect() as conn:
            conn.cursor().execute("SELECT 1")
        return jsonify(status="ok", db="postgresql" if USE_PG else "sqlite")
    except Exception as exc:
        return jsonify(status="error", detail=str(exc)), 503


@app.get("/deadlines")
def list_deadlines():
    with connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, subject, title, due, done FROM deadlines ORDER BY id")
        return jsonify(rows(cur))


@app.post("/deadlines")
def add_deadline():
    data = request.get_json(silent=True) or {}
    if not data.get("subject") or not data.get("title"):
        return jsonify(error="fields 'subject' and 'title' are required"), 400
    with connect() as conn:
        cur = conn.cursor()
        sql = f"INSERT INTO deadlines (subject, title, due) VALUES ({PH}, {PH}, {PH})"
        if USE_PG:
            cur.execute(sql + " RETURNING id", (data["subject"], data["title"], data.get("due")))
            new_id = cur.fetchone()[0]
        else:
            cur.execute(sql, (data["subject"], data["title"], data.get("due")))
            new_id = cur.lastrowid
    return jsonify(id=new_id, **{k: data.get(k) for k in ("subject", "title", "due")}), 201


@app.put("/deadlines/<int:item_id>/done")
def mark_done(item_id):
    with connect() as conn:
        cur = conn.cursor()
        cur.execute(f"UPDATE deadlines SET done = {PH} WHERE id = {PH}", (True, item_id))
        if cur.rowcount == 0:
            return jsonify(error="not found"), 404
    return jsonify(id=item_id, done=True)


@app.delete("/deadlines/<int:item_id>")
def delete(item_id):
    with connect() as conn:
        cur = conn.cursor()
        cur.execute(f"DELETE FROM deadlines WHERE id = {PH}", (item_id,))
        if cur.rowcount == 0:
            return jsonify(error="not found"), 404
    return "", 204


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
