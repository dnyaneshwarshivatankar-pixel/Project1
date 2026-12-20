import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, g

app = Flask(__name__)
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "db.sqlite")


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    # Delete the database if it exists, then regenerate it
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


@app.route("/")
def index():
    students = get_db().execute("SELECT * FROM students ORDER BY id DESC").fetchall()
    return render_template("index.html", students=students)


@app.route("/add", methods=["POST"])
def add():
    name = request.form.get("name", "").strip()
    if name:
        db = get_db()
        db.execute("INSERT INTO students (name) VALUES (?)", (name,))
        db.commit()
    return redirect(url_for("index"))


@app.route("/update/<int:student_id>", methods=["POST"])
def update(student_id):
    name = request.form.get("name", "").strip()
    if name:
        db = get_db()
        db.execute("UPDATE students SET name = ? WHERE id = ?", (name, student_id))
        db.commit()
    return redirect(url_for("index"))


@app.route("/delete/<int:student_id>", methods=["POST"])
def delete(student_id):
    db = get_db()
    db.execute("DELETE FROM students WHERE id = ?", (student_id,))
    db.commit()
    return redirect(url_for("index"))


if __name__ == "__main__":
    # use_reloader=False prevents the DB from being wiped twice on debug restart
    init_db()
    app.run(debug=True, use_reloader=False)