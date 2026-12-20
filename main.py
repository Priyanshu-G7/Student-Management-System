"""
Student Management System
By Priyanshu Kumar

A complete student records web app:
- Students: add, edit, delete, search, filter by course
- Attendance: mark present/absent per day
- Marks: record subject marks per student
- Settings: institute name, theme, academic year
- Dashboard with live statistics
- Export students to CSV

Backend: Python Flask + SQLite
Frontend: HTML, CSS, JavaScript (connected to the API)

Run:
    pip install flask
    python main.py
Then open http://127.0.0.1:5000
"""

import csv
import io
import os
import re
import sqlite3

from flask import Flask, Response, jsonify, request, send_from_directory

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "students.db")

app = Flask(__name__, static_folder=BASE_DIR, static_url_path="")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            roll TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL,
            course TEXT NOT NULL,
            phone TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
            date TEXT NOT NULL,
            status TEXT NOT NULL CHECK (status IN ('present', 'absent')),
            UNIQUE(student_id, date)
        );
        CREATE TABLE IF NOT EXISTS marks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
            subject TEXT NOT NULL,
            marks REAL NOT NULL,
            max_marks REAL NOT NULL DEFAULT 100
        );
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        INSERT OR IGNORE INTO settings (key, value) VALUES
            ('institute_name', 'My Institute'),
            ('theme', 'light'),
            ('academic_year', '2026-27');
        """
    )
    conn.commit()
    conn.close()


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate_student(data):
    for field in ("name", "roll", "email", "course"):
        if not str(data.get(field, "")).strip():
            return f"{field} is required"
    if not EMAIL_RE.match(str(data["email"]).strip()):
        return "Invalid email format"
    return None


@app.route("/")
def home():
    return send_from_directory(BASE_DIR, "index.html")


# ---------------- Students API ----------------

@app.route("/api/students", methods=["GET"])
def list_students():
    search = request.args.get("search", "").strip()
    course = request.args.get("course", "").strip()
    query = "SELECT * FROM students WHERE 1=1"
    params = []
    if search:
        query += " AND (name LIKE ? OR roll LIKE ? OR email LIKE ?)"
        like = f"%{search}%"
        params += [like, like, like]
    if course:
        query += " AND course = ?"
        params.append(course)
    query += " ORDER BY name"
    conn = get_db()
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/students", methods=["POST"])
def add_student():
    data = request.get_json(force=True)
    error = validate_student(data)
    if error:
        return jsonify({"error": error}), 400
    conn = get_db()
    try:
        cur = conn.execute(
            "INSERT INTO students (name, roll, email, course, phone) VALUES (?, ?, ?, ?, ?)",
            (
                data["name"].strip(),
                data["roll"].strip(),
                data["email"].strip(),
                data["course"].strip(),
                str(data.get("phone", "")).strip(),
            ),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({"error": "Roll number already exists"}), 409
    student = conn.execute(
        "SELECT * FROM students WHERE id = ?", (cur.lastrowid,)
    ).fetchone()
    conn.close()
    return jsonify(dict(student)), 201


@app.route("/api/students/<int:student_id>", methods=["PUT"])
def edit_student(student_id):
    data = request.get_json(force=True)
    error = validate_student(data)
    if error:
        return jsonify({"error": error}), 400
    conn = get_db()
    if not conn.execute(
        "SELECT id FROM students WHERE id = ?", (student_id,)
    ).fetchone():
        conn.close()
        return jsonify({"error": "Student not found"}), 404
    try:
        conn.execute(
            "UPDATE students SET name=?, roll=?, email=?, course=?, phone=? WHERE id=?",
            (
                data["name"].strip(),
                data["roll"].strip(),
                data["email"].strip(),
                data["course"].strip(),
                str(data.get("phone", "")).strip(),
                student_id,
            ),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({"error": "Roll number already exists"}), 409
    student = conn.execute(
        "SELECT * FROM students WHERE id = ?", (student_id,)
    ).fetchone()
    conn.close()
    return jsonify(dict(student))


@app.route("/api/students/<int:student_id>", methods=["DELETE"])
def delete_student(student_id):
    conn = get_db()
    cur = conn.execute("DELETE FROM students WHERE id = ?", (student_id,))
    conn.execute("DELETE FROM attendance WHERE student_id = ?", (student_id,))
    conn.execute("DELETE FROM marks WHERE student_id = ?", (student_id,))
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        return jsonify({"error": "Student not found"}), 404
    return jsonify({"message": "Student deleted"})


# ---------------- Attendance API ----------------

@app.route("/api/attendance", methods=["GET"])
def get_attendance():
    date = request.args.get("date", "")
    conn = get_db()
    rows = conn.execute(
        """SELECT s.id, s.name, s.roll, s.course, a.status
           FROM students s
           LEFT JOIN attendance a ON a.student_id = s.id AND a.date = ?
           ORDER BY s.name""",
        (date,),
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/attendance", methods=["POST"])
def save_attendance():
    data = request.get_json(force=True)
    date = data.get("date")
    records = data.get("records", [])
    if not date:
        return jsonify({"error": "Date is required"}), 400
    conn = get_db()
    for rec in records:
        if rec.get("status") in ("present", "absent"):
            conn.execute(
                """INSERT INTO attendance (student_id, date, status) VALUES (?, ?, ?)
                   ON CONFLICT(student_id, date) DO UPDATE SET status = excluded.status""",
                (rec["student_id"], date, rec["status"]),
            )
    conn.commit()
    conn.close()
    return jsonify({"message": "Attendance saved"})


# ---------------- Marks API ----------------

@app.route("/api/marks", methods=["GET"])
def list_marks():
    conn = get_db()
    rows = conn.execute(
        """SELECT m.id, m.student_id, s.name, s.roll, m.subject, m.marks, m.max_marks
           FROM marks m JOIN students s ON s.id = m.student_id
           ORDER BY s.name, m.subject"""
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/marks", methods=["POST"])
def add_marks():
    data = request.get_json(force=True)
    if not data.get("student_id") or not str(data.get("subject", "")).strip():
        return jsonify({"error": "Student and subject are required"}), 400
    try:
        marks = float(data["marks"])
        max_marks = float(data.get("max_marks", 100))
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "Marks must be a number"}), 400
    if marks < 0 or marks > max_marks:
        return jsonify({"error": "Marks must be between 0 and max marks"}), 400
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO marks (student_id, subject, marks, max_marks) VALUES (?, ?, ?, ?)",
        (data["student_id"], data["subject"].strip(), marks, max_marks),
    )
    conn.commit()
    conn.close()
    return jsonify({"id": cur.lastrowid, "message": "Marks added"}), 201


@app.route("/api/marks/<int:mark_id>", methods=["DELETE"])
def delete_marks(mark_id):
    conn = get_db()
    cur = conn.execute("DELETE FROM marks WHERE id = ?", (mark_id,))
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        return jsonify({"error": "Record not found"}), 404
    return jsonify({"message": "Marks deleted"})


# ---------------- Settings & Stats API ----------------

@app.route("/api/settings", methods=["GET"])
def get_settings():
    conn = get_db()
    rows = conn.execute("SELECT key, value FROM settings").fetchall()
    conn.close()
    return jsonify({r["key"]: r["value"] for r in rows})


@app.route("/api/settings", methods=["PUT"])
def save_settings():
    data = request.get_json(force=True)
    allowed = {"institute_name", "theme", "academic_year"}
    conn = get_db()
    for key, value in data.items():
        if key in allowed:
            conn.execute(
                """INSERT INTO settings (key, value) VALUES (?, ?)
                   ON CONFLICT(key) DO UPDATE SET value = excluded.value""",
                (key, str(value)),
            )
    conn.commit()
    conn.close()
    return jsonify({"message": "Settings saved"})


@app.route("/api/stats", methods=["GET"])
def stats():
    from datetime import date as today_date

    conn = get_db()
    total = conn.execute("SELECT COUNT(*) c FROM students").fetchone()["c"]
    courses = conn.execute(
        "SELECT COUNT(DISTINCT course) c FROM students"
    ).fetchone()["c"]
    present = conn.execute(
        "SELECT COUNT(*) c FROM attendance WHERE date = ? AND status = 'present'",
        (today_date.today().isoformat(),),
    ).fetchone()["c"]
    conn.close()
    return jsonify(
        {"total_students": total, "total_courses": courses, "present_today": present}
    )


@app.route("/api/export", methods=["GET"])
def export_csv():
    conn = get_db()
    rows = conn.execute(
        "SELECT id, name, roll, email, course, phone FROM students ORDER BY name"
    ).fetchall()
    conn.close()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Name", "Roll", "Email", "Course", "Phone"])
    for r in rows:
        writer.writerow([r["id"], r["name"], r["roll"], r["email"], r["course"], r["phone"]])
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=students.csv"},
    )


init_db()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
