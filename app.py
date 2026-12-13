
import os
import sqlite3
from pathlib import Path
from functools import wraps

from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

# Secret key from environment variable
app.config["SECRET_KEY"] = os.environ.get(
    "FLASK_SECRET_KEY",
    "local-development-secret-key"
)

# Local: tasks.db
# Render: set DB_PATH=/var/data/tasks.db
DB_PATH = Path(
    os.environ.get(
        "DB_PATH",
        str(Path(__file__).with_name("tasks.db"))
    )
)

DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT DEFAULT '',
                due_date TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'Pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)


# Initialize database when Flask/Gunicorn imports this file
init_db()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if len(username) < 3 or len(password) < 6:
            flash(
                "Username must be at least 3 characters and password at least 6 characters.",
                "error"
            )
            return render_template("register.html")

        try:
            with get_db() as conn:
                conn.execute(
                    "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                    (username, generate_password_hash(password))
                )

            flash("Account created. Please log in.", "success")
            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            flash("That username is already taken.", "error")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        with get_db() as conn:
            user = conn.execute(
                "SELECT * FROM users WHERE username = ?",
                (username,)
            ).fetchone()

        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("dashboard"))

        flash("Invalid username or password.", "error")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    with get_db() as conn:
        tasks = conn.execute(
            "SELECT * FROM tasks WHERE user_id = ? ORDER BY id DESC",
            (session["user_id"],)
        ).fetchall()

    counts = {
        "total": len(tasks),
        "pending": sum(t["status"] == "Pending" for t in tasks),
        "progress": sum(t["status"] == "In Progress" for t in tasks),
        "completed": sum(t["status"] == "Completed" for t in tasks),
    }

    return render_template(
        "dashboard.html",
        tasks=tasks,
        counts=counts
    )


@app.route("/tasks/add", methods=["POST"])
@login_required
def add_task():
    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()
    due_date = request.form.get("due_date", "")

    if not title:
        flash("Task title is required.", "error")
    else:
        with get_db() as conn:
            conn.execute(
                """INSERT INTO tasks
                (user_id, title, description, due_date)
                VALUES (?, ?, ?, ?)""",
                (session["user_id"], title, description, due_date)
            )

        flash("Task added successfully.", "success")

    return redirect(url_for("dashboard"))


@app.route("/tasks/<int:task_id>/update", methods=["POST"])
@login_required
def update_task(task_id):
    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()
    due_date = request.form.get("due_date", "")
    status = request.form.get("status", "Pending")

    if status not in ["Pending", "In Progress", "Completed"]:
        status = "Pending"

    if not title:
        flash("Task title cannot be empty.", "error")
    else:
        with get_db() as conn:
            result = conn.execute("""
                UPDATE tasks
                SET title = ?, description = ?, due_date = ?, status = ?
                WHERE id = ? AND user_id = ?
            """, (
                title, description, due_date,
                status, task_id, session["user_id"]
            ))

        flash(
            "Task updated." if result.rowcount else "Task not found.",
            "success" if result.rowcount else "error"
        )

    return redirect(url_for("dashboard"))


@app.route("/tasks/<int:task_id>/delete", methods=["POST"])
@login_required
def delete_task(task_id):
    with get_db() as conn:
        result = conn.execute(
            "DELETE FROM tasks WHERE id = ? AND user_id = ?",
            (task_id, session["user_id"])
        )

    flash(
        "Task deleted." if result.rowcount else "Task not found.",
        "success" if result.rowcount else "error"
    )

    return redirect(url_for("dashboard"))


if __name__ == "__main__":
    app.run(debug=True)
