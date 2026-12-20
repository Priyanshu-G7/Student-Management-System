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
- **Settings** — institute name, academic year, light/dark theme (saved and applied instantly)
- Validation: required fields, email format, unique roll number, marks range
- Safe rendering (no XSS) and parameterized SQL queries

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
├── index.html    # Frontend pages (Dashboard, Students, Attendance, Marks, Settings)
├── style.css     # Styling with light/dark theme
├── script.js     # Frontend logic connected to the API
└── README.md
```

## API

| Method | Endpoint | Description |
|--------|----------|-------------|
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
