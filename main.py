
from flask import Flask, request, jsonify, send_from_directory
import sqlite3
import os

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "students.db")


# Database Connection
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# Create Database and Table
def create_database():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            roll TEXT UNIQUE NOT NULL,
            email TEXT NOT NULL,
            course TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


# Open Website
@app.route("/")
def home():
    return send_from_directory(BASE_DIR, "index.html")


# Get All Students
@app.route("/api/students", methods=["GET"])
def get_students():

    conn = get_db()

    students = conn.execute(
        "SELECT * FROM students ORDER BY id DESC"
    ).fetchall()

    conn.close()

    return jsonify([dict(s) for s in students])


# Add Student
@app.route("/api/students", methods=["POST"])
def add_student():

    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()
    roll = str(data.get("roll", "")).strip()
    email = str(data.get("email", "")).strip()
    course = str(data.get("course", "")).strip()

    if not all([name, roll, email, course]):
        return jsonify({"error": "All fields are required"}), 400

    conn = get_db()

    try:
        conn.execute("""
            INSERT INTO students (name, roll, email, course)
            VALUES (?, ?, ?, ?)
        """, (name, roll, email, course))

        conn.commit()

        return jsonify({
            "message": "Student added successfully"
        }), 201

    except sqlite3.IntegrityError:
        return jsonify({
            "error": "Roll number already exists"
        }), 409

    finally:
        conn.close()


# Update Student
@app.route("/api/students/<int:student_id>", methods=["PUT"])
def update_student(student_id):

    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()
    roll = str(data.get("roll", "")).strip()
    email = str(data.get("email", "")).strip()
    course = str(data.get("course", "")).strip()

    if not all([name, roll, email, course]):
        return jsonify({"error": "All fields are required"}), 400

    conn = get_db()

    try:
        cursor = conn.execute("""
            UPDATE students
            SET name=?, roll=?, email=?, course=?
            WHERE id=?
        """, (name, roll, email, course, student_id))

        conn.commit()

        if cursor.rowcount == 0:
            return jsonify({"error": "Student not found"}), 404

        return jsonify({"message": "Student updated successfully"})

    except sqlite3.IntegrityError:
        return jsonify({"error": "Roll number already exists"}), 409

    finally:
        conn.close()


# Delete Student
@app.route("/api/students/<int:student_id>", methods=["DELETE"])
def delete_student(student_id):

    conn = get_db()

    cursor = conn.execute(
        "DELETE FROM students WHERE id=?",
        (student_id,)
    )

    conn.commit()
    conn.close()

    if cursor.rowcount == 0:
        return jsonify({"error": "Student not found"}), 404

    return jsonify({"message": "Student deleted successfully"})


# Start Application
if __name__ == "__main__":

    create_database()

    print("===================================")
    print(" STUDENT MANAGEMENT SYSTEM")
    print("===================================")
    print("Database Connected Successfully!")
    print("Server: http://127.0.0.1:5000")

    app.run(debug=True, port=5000)
