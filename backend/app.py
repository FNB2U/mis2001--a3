"""Task Manager backend (Flask REST API).

Database:
  - If DATABASE_URL is set (e.g. postgresql://user:pass@db:5432/tasks) -> PostgreSQL
  - Otherwise -> local SQLite file (tasks.db), handy for running without Docker
"""
import os
import sqlite3
import time

from flask import Flask, g, jsonify, request

DATABASE_URL = os.getenv("DATABASE_URL", "")
USE_POSTGRES = DATABASE_URL.startswith("postgres")
SQLITE_PATH = os.getenv("SQLITE_PATH", "tasks.db")

if USE_POSTGRES:
    import psycopg2
    import psycopg2.extras

app = Flask(__name__)


# ---------------------------------------------------------------- database
def get_db():
    if "db" not in g:
        if USE_POSTGRES:
            g.db = psycopg2.connect(DATABASE_URL)
        else:
            g.db = sqlite3.connect(SQLITE_PATH)
            g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


PH = "%s" if USE_POSTGRES else "?"  # SQL placeholder style


def query(sql, params=(), one=False, commit=False):
    db = get_db()
    sql = sql.replace("?", PH)
    if USE_POSTGRES:
        cur = db.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    else:
        cur = db.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall() if cur.description else []
    if commit:
        db.commit()
    rows = [dict(r) for r in rows]
    for r in rows:
        if "done" in r:
            r["done"] = bool(r["done"])
    return (rows[0] if rows else None) if one else rows


def init_db(retries=15, delay=2):
    """Create the table; retry while the database container is starting."""
    pk = "SERIAL PRIMARY KEY" if USE_POSTGRES else "INTEGER PRIMARY KEY AUTOINCREMENT"
    ddl = f"""CREATE TABLE IF NOT EXISTS tasks (
        id {pk},
        title VARCHAR(200) NOT NULL,
        done BOOLEAN NOT NULL DEFAULT FALSE
    )"""
    for attempt in range(1, retries + 1):
        try:
            with app.app_context():
                query(ddl, commit=True)
            return
        except Exception as exc:  # database not ready yet
            print(f"[init_db] attempt {attempt}/{retries} failed: {exc}", flush=True)
            time.sleep(delay)
    raise RuntimeError("Could not connect to the database")


# -------------------------------------------------------------------- CORS
# Needed only when the frontend is served from a different port (local mode).
@app.after_request
def add_cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    resp.headers["Access-Control-Allow-Methods"] = "GET,POST,PATCH,DELETE,OPTIONS"
    return resp


# ------------------------------------------------------------------ routes
@app.get("/api/health")
def health():
    query("SELECT 1")
    return jsonify(status="ok", database="postgres" if USE_POSTGRES else "sqlite")


@app.get("/api/tasks")
def list_tasks():
    return jsonify(query("SELECT id, title, done FROM tasks ORDER BY id"))


@app.post("/api/tasks")
def create_task():
    title = ((request.get_json(silent=True) or {}).get("title") or "").strip()
    if not title:
        return jsonify(error="title is required"), 400
    if USE_POSTGRES:
        task = query("INSERT INTO tasks (title, done) VALUES (?, FALSE) "
                     "RETURNING id, title, done", (title,), one=True, commit=True)
    else:
        query("INSERT INTO tasks (title, done) VALUES (?, 0)", (title,), commit=True)
        task = query("SELECT id, title, done FROM tasks ORDER BY id DESC LIMIT 1", one=True)
    return jsonify(task), 201


@app.patch("/api/tasks/<int:task_id>")
def toggle_task(task_id):
    task = query("SELECT id, title, done FROM tasks WHERE id = ?", (task_id,), one=True)
    if task is None:
        return jsonify(error="not found"), 404
    query("UPDATE tasks SET done = ? WHERE id = ?", (not task["done"], task_id), commit=True)
    task["done"] = not task["done"]
    return jsonify(task)


@app.delete("/api/tasks/<int:task_id>")
def delete_task(task_id):
    query("DELETE FROM tasks WHERE id = ?", (task_id,), commit=True)
    return "", 204


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)), debug=True)
