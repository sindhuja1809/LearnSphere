
import os
import sqlite3

from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv


# --------------------------------------------------
# PATHS AND ENVIRONMENT SETTINGS
# --------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

load_dotenv(os.path.join(BASE_DIR, ".env"))

DATABASE = os.path.join(BASE_DIR, "learnsphere.db")

app = Flask(__name__)

app.secret_key = os.getenv("SECRET_KEY")

if not app.secret_key:
    raise RuntimeError(
        "SECRET_KEY is missing. Add it to backend/.env"
    )


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# --------------------------------------------------
# DATABASE TABLES AND MIGRATIONS
# --------------------------------------------------

def create_tables():

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            task TEXT NOT NULL,
            completed INTEGER DEFAULT 0,
            priority TEXT DEFAULT 'Medium',
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL DEFAULT 'Untitled Note',
            content TEXT NOT NULL DEFAULT '',
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    # Check existing task columns
    task_columns = [
        row["name"]
        for row in cursor.execute("PRAGMA table_info(tasks)").fetchall()
    ]

    if "priority" not in task_columns:
        cursor.execute("""
            ALTER TABLE tasks
            ADD COLUMN priority TEXT DEFAULT 'Medium'
        """)

    # Check existing notes columns
    note_columns = [
        row["name"]
        for row in cursor.execute("PRAGMA table_info(notes)").fetchall()
    ]

    if "user_id" not in note_columns:
        cursor.execute("""
            ALTER TABLE notes
            ADD COLUMN user_id INTEGER
        """)

    if "title" not in note_columns:
        cursor.execute("""
            ALTER TABLE notes
            ADD COLUMN title TEXT NOT NULL DEFAULT 'Untitled Note'
        """)

    if "content" not in note_columns:
        old_content_column = None

        for column in ["note", "notes", "description", "text", "body"]:
            if column in note_columns:
                old_content_column = column
                break

        if old_content_column:
            cursor.execute(
                f'ALTER TABLE notes RENAME COLUMN "{old_content_column}" TO content'
            )
        else:
            cursor.execute("""
                ALTER TABLE notes
                ADD COLUMN content TEXT NOT NULL DEFAULT ''
            """)

    conn.commit()
    conn.close()


# --------------------------------------------------
# HOME PAGE
# --------------------------------------------------

@app.route("/")
def home():
    return render_template("index.html")


# --------------------------------------------------
# SIGNUP
# --------------------------------------------------

@app.route("/signup", methods=["GET", "POST"])
def signup():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Please fill in all fields.")
            return redirect(url_for("signup"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.")
            return redirect(url_for("signup"))

        hashed_password = generate_password_hash(password)

        conn = get_db()

        try:
            conn.execute("""
                INSERT INTO users (name, email, password)
                VALUES (?, ?, ?)
            """, (name, email, hashed_password))

            conn.commit()
            flash("Account created successfully. Please login.")

            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            flash("Email already registered.")

        finally:
            conn.close()

    return render_template("signup.html")


# --------------------------------------------------
# LOGIN
# --------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_db()

        user = conn.execute("""
            SELECT * FROM users WHERE email = ?
        """, (email,)).fetchone()

        conn.close()

        if user and check_password_hash(user["password"], password):

            session["user_id"] = user["id"]
            session["user_name"] = user["name"]

            return redirect(url_for("dashboard"))

        flash("Invalid email or password.")

    return render_template("login.html")


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]

    conn = get_db()

    tasks = conn.execute("""
        SELECT * FROM tasks
        WHERE user_id = ?
        ORDER BY id DESC
    """, (user_id,)).fetchall()

    notes = conn.execute("""
        SELECT * FROM notes
        WHERE user_id = ?
        ORDER BY id DESC
    """, (user_id,)).fetchall()

    total_tasks = len(tasks)

    completed_tasks = sum(
        1 for task in tasks if task["completed"]
    )

    pending_tasks = total_tasks - completed_tasks

    total_notes = len(notes)

    if total_tasks > 0:
        progress = int((completed_tasks / total_tasks) * 100)
    else:
        progress = 0

    conn.close()

    return render_template(
        "dashboard.html",
        name=session["user_name"],
        tasks=tasks,
        notes=notes,
        total_tasks=total_tasks,
        completed_tasks=completed_tasks,
        pending_tasks=pending_tasks,
        total_notes=total_notes,
        progress=progress
    )


# --------------------------------------------------
# ADD TASK
# --------------------------------------------------

@app.route("/add_task", methods=["POST"])
def add_task():

    if "user_id" not in session:
        return redirect(url_for("login"))

    task = request.form.get("task", "").strip()
    priority = request.form.get("priority", "Medium")

    if priority not in ["High", "Medium", "Low"]:
        priority = "Medium"

    if task:

        conn = get_db()

        conn.execute("""
            INSERT INTO tasks (user_id, task, priority)
            VALUES (?, ?, ?)
        """, (session["user_id"], task, priority))

        conn.commit()
        conn.close()

    return redirect(url_for("dashboard"))


# --------------------------------------------------
# COMPLETE / UNDO TASK
# --------------------------------------------------

@app.route("/complete_task/<int:task_id>", methods=["POST"])
def complete_task(task_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()

    conn.execute("""
        UPDATE tasks
        SET completed = 1 - completed
        WHERE id = ? AND user_id = ?
    """, (task_id, session["user_id"]))

    conn.commit()
    conn.close()

    return redirect(url_for("dashboard"))


# --------------------------------------------------
# DELETE TASK
# --------------------------------------------------

@app.route("/delete_task/<int:task_id>", methods=["POST"])
def delete_task(task_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()

    conn.execute("""
        DELETE FROM tasks
        WHERE id = ? AND user_id = ?
    """, (task_id, session["user_id"]))

    conn.commit()
    conn.close()

    return redirect(url_for("dashboard"))


# --------------------------------------------------
# ADD STUDY NOTE
# --------------------------------------------------

@app.route("/add_note", methods=["POST"])
def add_note():

    if "user_id" not in session:
        return redirect(url_for("login"))

    title = request.form.get("title", "Untitled Note").strip()
    content = request.form.get("content", "").strip()

    if not title:
        title = "Untitled Note"

    if content:

        conn = get_db()

        conn.execute("""
            INSERT INTO notes (user_id, title, content)
            VALUES (?, ?, ?)
        """, (session["user_id"], title, content))

        conn.commit()
        conn.close()

    return redirect(url_for("dashboard"))


# --------------------------------------------------
# DELETE STUDY NOTE
# --------------------------------------------------

@app.route("/delete_note/<int:note_id>", methods=["POST"])
def delete_note(note_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()

    conn.execute("""
        DELETE FROM notes
        WHERE id = ? AND user_id = ?
    """, (note_id, session["user_id"]))

    conn.commit()
    conn.close()

    return redirect(url_for("dashboard"))


# --------------------------------------------------
# MY TASKS
# --------------------------------------------------

@app.route("/my_tasks")
def my_tasks():

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()

    tasks = conn.execute("""
        SELECT * FROM tasks
        WHERE user_id = ?
        ORDER BY id DESC
    """, (session["user_id"],)).fetchall()

    conn.close()

    return render_template(
        "dashboard.html",
        name=session["user_name"],
        tasks=tasks,
        notes=[],
        total_tasks=len(tasks),
        completed_tasks=sum(1 for task in tasks if task["completed"]),
        pending_tasks=sum(1 for task in tasks if not task["completed"]),
        total_notes=0,
        progress=0
    )


# --------------------------------------------------
# LOGOUT
# --------------------------------------------------

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("home"))


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":

    create_tables()

    app.run(debug=False)
