import os
import time

import pymysql
from flask import Flask, jsonify, request

app = Flask(__name__)


def db():
    return pymysql.connect(
        host=os.getenv("DB_HOST", "db"),
        user=os.getenv("DB_USER", "opstask"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "opstask"),
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
    )


def init_db():
    last_error = None
    for _ in range(30):
        try:
            with db() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        CREATE TABLE IF NOT EXISTS tasks (
                            id INT AUTO_INCREMENT PRIMARY KEY,
                            title VARCHAR(255) NOT NULL,
                            status VARCHAR(32) NOT NULL DEFAULT 'open',
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        )
                    """)
            return
        except Exception as exc:
            last_error = exc
            time.sleep(2)
    raise RuntimeError(f"Database is not ready: {last_error}")


@app.get("/")
def index():
    return jsonify(service="opstask-api", status="running")


@app.get("/health")
def health():
    try:
        with db() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
        return jsonify(status="ok", database="ok")
    except Exception as exc:
        return jsonify(status="error", database=str(exc)), 503


@app.get("/tasks")
def list_tasks():
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, title, status, created_at FROM tasks ORDER BY id DESC"
            )
            tasks = cur.fetchall()
    for task in tasks:
        task["created_at"] = str(task["created_at"])
    return jsonify(tasks=tasks)


@app.post("/tasks")
def create_task():
    data = request.get_json(silent=True) or {}
    title = str(data.get("title", "")).strip()
    if not title:
        return jsonify(error="title is required"), 400

    with db() as conn:
        with conn.cursor() as cur:
            cur.execute("INSERT INTO tasks (title) VALUES (%s)", (title,))
            task_id = cur.lastrowid
            cur.execute(
                "SELECT id, title, status, created_at FROM tasks WHERE id = %s",
                (task_id,),
            )
            task = cur.fetchone()

    task["created_at"] = str(task["created_at"])
    return jsonify(task=task), 201


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000)
