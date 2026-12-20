import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, g

app = Flask(__name__)
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "db.sqlite")


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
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
    conn.executescript(
        """
        CREATE TABLE patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            age INTEGER NOT NULL,
            gender TEXT NOT NULL,
            phone TEXT
        );

        CREATE TABLE doctors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            specialization TEXT NOT NULL
        );

        CREATE TABLE appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            doctor_id INTEGER NOT NULL,
            appointment_date TEXT NOT NULL,
            reason TEXT,
            FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE,
            FOREIGN KEY (doctor_id) REFERENCES doctors(id) ON DELETE CASCADE
        );
        """
    )
    # Seed data
    conn.executemany(
        "INSERT INTO doctors (name, specialization) VALUES (?, ?)",
        [
            ("Dr. Sharma", "Cardiology"),
            ("Dr. Patil", "Orthopedics"),
            ("Dr. Rao", "General Medicine"),
        ],
    )
    conn.executemany(
        "INSERT INTO patients (name, age, gender, phone) VALUES (?, ?, ?, ?)",
        [
            ("Amit Kumar", 34, "Male", "9876543210"),
            ("Sneha Desai", 28, "Female", "9123456780"),
        ],
    )
    conn.commit()
    conn.close()


@app.route("/")
def index():
    db = get_db()
    patients = db.execute("SELECT * FROM patients ORDER BY id DESC").fetchall()
    doctors = db.execute("SELECT * FROM doctors ORDER BY id DESC").fetchall()
    appointments = db.execute(
        """
        SELECT a.id, a.appointment_date, a.reason,
               p.name AS patient_name, d.name AS doctor_name, d.specialization
        FROM appointments a
        JOIN patients p ON p.id = a.patient_id
        JOIN doctors d ON d.id = a.doctor_id
        ORDER BY a.appointment_date
        """
    ).fetchall()
    return render_template(
        "index.html", patients=patients, doctors=doctors, appointments=appointments
    )


@app.route("/patients/add", methods=["POST"])
def add_patient():
    name = request.form.get("name", "").strip()
    age = request.form.get("age", "").strip()
    gender = request.form.get("gender", "").strip()
    phone = request.form.get("phone", "").strip()
    if name and age.isdigit() and gender:
        db = get_db()
        db.execute(
            "INSERT INTO patients (name, age, gender, phone) VALUES (?, ?, ?, ?)",
            (name, int(age), gender, phone),
        )
        db.commit()
    return redirect(url_for("index"))


@app.route("/patients/delete/<int:patient_id>", methods=["POST"])
def delete_patient(patient_id):
    db = get_db()
    db.execute("DELETE FROM patients WHERE id = ?", (patient_id,))
    db.commit()
    return redirect(url_for("index"))


@app.route("/doctors/add", methods=["POST"])
def add_doctor():
    name = request.form.get("name", "").strip()
    specialization = request.form.get("specialization", "").strip()
    if name and specialization:
        db = get_db()
        db.execute(
            "INSERT INTO doctors (name, specialization) VALUES (?, ?)",
            (name, specialization),
        )
        db.commit()
    return redirect(url_for("index"))


@app.route("/doctors/delete/<int:doctor_id>", methods=["POST"])
def delete_doctor(doctor_id):
    db = get_db()
    db.execute("DELETE FROM doctors WHERE id = ?", (doctor_id,))
    db.commit()
    return redirect(url_for("index"))


@app.route("/appointments/add", methods=["POST"])
def add_appointment():
    patient_id = request.form.get("patient_id")
    doctor_id = request.form.get("doctor_id")
    date = request.form.get("appointment_date", "").strip()
    reason = request.form.get("reason", "").strip()
    if patient_id and doctor_id and date:
        db = get_db()
        db.execute(
            """
            INSERT INTO appointments (patient_id, doctor_id, appointment_date, reason)
            VALUES (?, ?, ?, ?)
            """,
            (patient_id, doctor_id, date, reason),
        )
        db.commit()
    return redirect(url_for("index"))


@app.route("/appointments/delete/<int:appointment_id>", methods=["POST"])
def delete_appointment(appointment_id):
    db = get_db()
    db.execute("DELETE FROM appointments WHERE id = ?", (appointment_id,))
    db.commit()
    return redirect(url_for("index"))


if __name__ == "__main__":
    # use_reloader=False prevents the DB from being wiped twice on debug restart
    init_db()
    app.run(debug=True, use_reloader=False)