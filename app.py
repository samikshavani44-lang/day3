import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = "change-this-secret-key"
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "db.sqlite")

PER_PAGE = 5
DEPARTMENTS = ["HR", "Engineering", "Finance", "Sales", "Marketing", "Operations"]


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    # If the database exists, delete it and regenerate
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    conn = get_db()
    conn.execute(
        """
        CREATE TABLE employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            phone TEXT,
            department TEXT NOT NULL,
            position TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


def back_to_list():
    """Redirect to the list, keeping the current search, filter and page."""
    return redirect(
        url_for(
            "index",
            q=request.form.get("q", ""),
            department=request.form.get("department_filter", ""),
            page=request.form.get("page", 1),
        )
    )


def read_employee_form():
    return (
        request.form.get("name", "").strip(),
        request.form.get("email", "").strip(),
        request.form.get("phone", "").strip(),
        request.form.get("department", "").strip(),
        request.form.get("position", "").strip(),
    )


@app.route("/")
def index():
    q = request.args.get("q", "").strip()
    department = request.args.get("department", "").strip()
    page = request.args.get("page", 1, type=int)

    where, params = [], []
    if q:
        where.append("(name LIKE ? OR email LIKE ? OR position LIKE ?)")
        params += [f"%{q}%"] * 3
    if department:
        where.append("department = ?")
        params.append(department)
    where_sql = ("WHERE " + " AND ".join(where)) if where else ""

    conn = get_db()
    total = conn.execute(
        f"SELECT COUNT(*) FROM employees {where_sql}", params
    ).fetchone()[0]

    total_pages = max(1, (total + PER_PAGE - 1) // PER_PAGE)
    page = min(max(page, 1), total_pages)  # keep page in valid range
    offset = (page - 1) * PER_PAGE

    employees = conn.execute(
        f"SELECT * FROM employees {where_sql} ORDER BY id DESC LIMIT ? OFFSET ?",
        params + [PER_PAGE, offset],
    ).fetchall()
    conn.close()

    return render_template(
        "index.html",
        employees=employees,
        departments=DEPARTMENTS,
        q=q,
        department=department,
        page=page,
        total_pages=total_pages,
        total=total,
    )


@app.route("/add", methods=["POST"])
def add():
    name, email, phone, department, position = read_employee_form()
    if not (name and email and department and position):
        flash("Name, email, department and position are required.", "danger")
        return back_to_list()
    try:
        conn = get_db()
        conn.execute(
            "INSERT INTO employees (name, email, phone, department, position) "
            "VALUES (?, ?, ?, ?, ?)",
            (name, email, phone, department, position),
        )
        conn.commit()
        conn.close()
        flash("Employee added successfully.", "success")
    except sqlite3.IntegrityError:
        flash("An employee with this email already exists.", "danger")
    return back_to_list()


@app.route("/update/<int:emp_id>", methods=["POST"])
def update(emp_id):
    name, email, phone, department, position = read_employee_form()
    if not (name and email and department and position):
        flash("Name, email, department and position are required.", "danger")
        return back_to_list()
    try:
        conn = get_db()
        conn.execute(
            "UPDATE employees SET name=?, email=?, phone=?, department=?, position=? "
            "WHERE id=?",
            (name, email, phone, department, position, emp_id),
        )
        conn.commit()
        conn.close()
        flash("Employee updated successfully.", "success")
    except sqlite3.IntegrityError:
        flash("Another employee already uses this email.", "danger")
    return back_to_list()


@app.route("/delete/<int:emp_id>", methods=["POST"])
def delete(emp_id):
    conn = get_db()
    conn.execute("DELETE FROM employees WHERE id = ?", (emp_id,))
    conn.commit()
    conn.close()
    flash("Employee deleted.", "warning")
    return back_to_list()


if __name__ == "__main__":
    init_db()
    # use_reloader=False so the DB isn't deleted/recreated twice on startup
    app.run(debug=True, use_reloader=False)