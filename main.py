"""
Student Management System
By Priyanshu Kumar

A complete student records web app:
- Students: add, edit, delete, search, filter by course
- Attendance: mark present/absent per day
- Marks: record subject marks per student
- Settings: institute name, theme, academic year, admin password
- Login: Admin (admin / admin123 by default) and Student (roll number + password)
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
import hashlib
import hmac
import io
import os
import re
import secrets
import sqlite3
from functools import wraps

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
            password TEXT DEFAULT '',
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
    # Migration for older databases without the password column
    cols = [r["name"] for r in conn.execute("PRAGMA table_info(students)")]
    if "password" not in cols:
        conn.execute("ALTER TABLE students ADD COLUMN password TEXT DEFAULT ''")
    # Default admin password hash (admin123), only if not already set
    conn.execute(
        "INSERT OR IGNORE INTO settings (key, value) VALUES ('admin_password_hash', ?)",
        (hash_password("admin123"),),
    )
    conn.commit()
    conn.close()


# ---------------- Auth helpers ----------------

def hash_password(password):
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 100_000)
    return f"{salt}${digest.hex()}"


def verify_password(password, stored):
    if not stored or "$" not in stored:
        return False
    salt, expected = stored.split("$", 1)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 100_000)
    return hmac.compare_digest(digest.hex(), expected)


# In-memory token store: token -> {"role": "admin"} or {"role": "student", "student_id": id}
TOKENS = {}


def current_auth():
    header = request.headers.get("Authorization", "")
    if header.startswith("Bearer "):
        return TOKENS.get(header[7:].strip())
    return None


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth = current_auth()
        if not auth or auth.get("role") != "admin":
            return jsonify({"error": "Admin login required"}), 401
        return fn(*args, **kwargs)
    return wrapper


def public_student(row):
    data = dict(row)
    data.pop("password", None)
    return data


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


# ---------------- Login API ----------------

@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json(force=True)
    role = data.get("role")
    password = str(data.get("password", ""))
    if role == "admin":
        username = str(data.get("username", "")).strip()
        conn = get_db()
        row = conn.execute(
            "SELECT value FROM settings WHERE key = 'admin_password_hash'"
        ).fetchone()
        conn.close()
        if username != "admin" or not row or not verify_password(password, row["value"]):
            return jsonify({"error": "Invalid admin username or password"}), 401
        token = secrets.token_hex(24)
        TOKENS[token] = {"role": "admin"}
        return jsonify({"token": token, "role": "admin"})
    if role == "student":
        roll = str(data.get("roll", data.get("username", ""))).strip()
        conn = get_db()
        student = conn.execute(
            "SELECT * FROM students WHERE roll = ?", (roll,)
        ).fetchone()
        conn.close()
        if not student or not verify_password(password, student["password"]):
            return jsonify({"error": "Invalid roll number or password"}), 401
        token = secrets.token_hex(24)
        TOKENS[token] = {"role": "student", "student_id": student["id"]}
        return jsonify(
            {"token": token, "role": "student", "student": public_student(student)}
        )
    return jsonify({"error": "Role must be admin or student"}), 400


@app.route("/api/me", methods=["GET"])
def me():
    auth = current_auth()
    if not auth or auth.get("role") != "student":
        return jsonify({"error": "Student login required"}), 401
    conn = get_db()
    student = conn.execute(
        "SELECT * FROM students WHERE id = ?", (auth["student_id"],)
    ).fetchone()
    if not student:
        conn.close()
        return jsonify({"error": "Student not found"}), 404
    marks = conn.execute(
        "SELECT id, subject, marks, max_marks FROM marks WHERE student_id = ? ORDER BY subject",
        (auth["student_id"],),
    ).fetchall()
    attendance = conn.execute(
        """SELECT
             SUM(CASE WHEN status='present' THEN 1 ELSE 0 END) AS present,
             SUM(CASE WHEN status='absent' THEN 1 ELSE 0 END) AS absent
           FROM attendance WHERE student_id = ?""",
        (auth["student_id"],),
    ).fetchone()
    conn.close()
    return jsonify(
        {
            "student": public_student(student),
            "marks": [dict(m) for m in marks],
            "attendance": {
                "present": attendance["present"] or 0,
                "absent": attendance["absent"] or 0,
            },
        }
    )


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
    return jsonify([public_student(r) for r in rows])


@app.route("/api/students", methods=["POST"])
@admin_required
def add_student():
    data = request.get_json(force=True)
    error = validate_student(data)
    if error:
        return jsonify({"error": error}), 400
    conn = get_db()
    try:
        password = str(data.get("password", "")).strip() or data["roll"].strip()
        cur = conn.execute(
            "INSERT INTO students (name, roll, email, course, phone, password) VALUES (?, ?, ?, ?, ?, ?)",
            (
                data["name"].strip(),
                data["roll"].strip(),
                data["email"].strip(),
                data["course"].strip(),
                str(data.get("phone", "")).strip(),
                hash_password(password),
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
    return jsonify(public_student(student)), 201


@app.route("/api/students/<int:student_id>", methods=["PUT"])
@admin_required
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
        new_password = str(data.get("password", "")).strip()
        if new_password:
            conn.execute(
                "UPDATE students SET password=? WHERE id=?",
                (hash_password(new_password), student_id),
            )
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({"error": "Roll number already exists"}), 409
    student = conn.execute(
        "SELECT * FROM students WHERE id = ?", (student_id,)
    ).fetchone()
    conn.close()
    return jsonify(public_student(student))


@app.route("/api/students/<int:student_id>", methods=["DELETE"])
@admin_required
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
@admin_required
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
@admin_required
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
@admin_required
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
    rows = conn.execute(
        "SELECT key, value FROM settings WHERE key != 'admin_password_hash'"
    ).fetchall()
    conn.close()
    return jsonify({r["key"]: r["value"] for r in rows})


@app.route("/api/settings", methods=["PUT"])
@admin_required
def save_settings():
    data = request.get_json(force=True)
    allowed = {"institute_name", "theme", "academic_year"}
    conn = get_db()
    new_admin_password = str(data.get("admin_password", "")).strip()
    if new_admin_password:
        if len(new_admin_password) < 6:
            conn.close()
            return jsonify({"error": "Admin password must be at least 6 characters"}), 400
        conn.execute(
            """INSERT INTO settings (key, value) VALUES ('admin_password_hash', ?)
               ON CONFLICT(key) DO UPDATE SET value = excluded.value""",
            (hash_password(new_admin_password),),
        )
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
@admin_required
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
