# Student Management System

By **Priyanshu Kumar** — B.Tech Information Technology '27, SVSU Meerut

A complete student records web application with a Python Flask + SQLite backend
and an HTML/CSS/JavaScript frontend connected to the API.

**Live demo:** https://priyanshu-g7.github.io/Student-Management-System/
(demo runs in the browser with localStorage; run locally for the full Flask + SQLite version)

## Features

- **Dashboard** — live statistics: total students, total courses, present today
- **Students** — add, **edit**, delete, live search, export to CSV
- **Attendance** — mark present/absent for any date and save
- **Marks** — record subject marks per student with percentage
- **Admin & Student Login** — separate logins with role-based access (see below)
- **Settings** — institute name, academic year, light/dark theme, change admin password
- Validation: required fields, email format, unique roll number, marks range
- Safe rendering (no XSS) and parameterized SQL queries

## Login

The app opens with a login screen — choose the **Admin** or **Student** tab.

| Role | Username | Password |
|------|----------|----------|
| **Admin** | `admin` | `admin123` (default — change it in **Settings → Change Admin Password**) |
| **Student** | Roll number | Password set by admin when adding the student; if left blank, the password is the **roll number** itself |

- **Admin** sees everything: dashboard, students (add/edit/delete), attendance, marks, settings, CSV export.
- **Student** sees only **My Profile**: own details, attendance (present/absent counts and %), and own marks with percentage.
- Passwords are stored hashed (salted PBKDF2) in the backend and never returned by the API.
- Admin API endpoints require a login token (`Authorization: Bearer <token>` from `POST /api/login`).

## Tech Stack

- **Backend:** Python, Flask, SQLite
- **Frontend:** HTML, CSS, JavaScript

## Run Locally

```bash
pip install flask
python main.py
```

Then open http://127.0.0.1:5000 in your browser.
The SQLite database (`students.db`) is created automatically.

## Project Structure

```
Student-Management-System/
├── main.py       # Flask backend + REST API + SQLite
├── index.html    # Frontend pages (Login, Dashboard, Students, Attendance, Marks, Settings, My Profile)
├── style.css     # Styling with light/dark theme
├── script.js     # Frontend logic connected to the API
└── README.md
```

## API

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/login` | Login as admin or student, returns token |
| GET | `/api/me` | Logged-in student's profile, marks, attendance |
| GET | `/api/students` | List / search students |
| POST | `/api/students` | Add a student |
| PUT | `/api/students/<id>` | Edit a student |
| DELETE | `/api/students/<id>` | Delete a student |
| GET/POST | `/api/attendance` | View / save attendance |
| GET/POST | `/api/marks` | View / add marks |
| DELETE | `/api/marks/<id>` | Delete a marks record |
| GET/PUT | `/api/settings` | View / save settings |
| GET | `/api/stats` | Dashboard statistics |
| GET | `/api/export` | Export students as CSV |

## Links

- Portfolio: https://priyanshu-g7.github.io/portfolio-website/
- LinkedIn: https://www.linkedin.com/in/priyanshu-kumar-svsu/
