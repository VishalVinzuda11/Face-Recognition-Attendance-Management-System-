"""
routes/employees.py — Employee CRUD (admin only for create/update/delete)
"""
from datetime import date as date_type
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from werkzeug.security import generate_password_hash
from models.database import db
from models.user import User
from models.employee import Employee
from utils.auth_utils import admin_required

employees_bp = Blueprint("employees", __name__, url_prefix="/employees")


@employees_bp.route("/")
@login_required
def list_employees():
    q          = request.args.get("q", "").strip()
    dept       = request.args.get("department", "")
    page       = request.args.get("page", 1, type=int)

    query = Employee.query.join(User).filter(Employee.is_active == True)
    if q:
        query = query.filter(User.full_name.ilike(f"%{q}%"))
    if dept:
        query = query.filter(Employee.department == dept)

    employees  = query.order_by(Employee.emp_id).paginate(page=page, per_page=15)
    departments = db.session.query(Employee.department).distinct().all()
    departments = [d[0] for d in departments]

    return render_template(
        "employees/list.html",
        employees=employees,
        departments=departments,
        q=q,
        selected_dept=dept,
    )


@employees_bp.route("/add", methods=["GET", "POST"])
@admin_required
def add_employee():
    if request.method == "POST":
        errors = _save_employee(None)
        if not errors:
            flash("Employee added successfully! ✅", "success")
            return redirect(url_for("employees.list_employees"))
        for e in errors:
            flash(e, "danger")

    return render_template("employees/form.html", employee=None, action="Add")


@employees_bp.route("/<int:emp_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_employee(emp_id):
    employee = Employee.query.get_or_404(emp_id)

    if request.method == "POST":
        errors = _save_employee(employee)
        if not errors:
            flash("Employee updated successfully! ✅", "success")
            return redirect(url_for("employees.list_employees"))
        for e in errors:
            flash(e, "danger")

    return render_template("employees/form.html", employee=employee, action="Edit")


@employees_bp.route("/<int:emp_id>/delete", methods=["POST"])
@admin_required
def delete_employee(emp_id):
    employee = Employee.query.get_or_404(emp_id)
    employee.is_active = False  # soft delete
    db.session.commit()
    flash(f"Employee {employee.emp_id} deactivated.", "warning")
    return redirect(url_for("employees.list_employees"))


@employees_bp.route("/api/list")
@login_required
def api_list():
    """JSON list — used by face recognition dropdown."""
    employees = Employee.query.join(User).filter(Employee.is_active == True).all()
    return jsonify([e.to_dict() for e in employees])


# ──────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────

def _save_employee(employee: Employee | None) -> list:
    """Validate and save employee from POST data. Returns list of error strings."""
    errors = []
    f = request.form

    full_name   = f.get("full_name", "").strip()
    email       = f.get("email", "").strip().lower()
    phone       = f.get("phone", "").strip()
    department  = f.get("department", "").strip()
    designation = f.get("designation", "").strip()
    address     = f.get("address", "").strip()
    date_joined = f.get("date_joined", "")

    if not all([full_name, email, department]):
        errors.append("Full name, email, and department are required.")
        return errors

    if employee is None:
        # Create new user + employee
        password = f.get("password", "Employee@123")
        username = email.split("@")[0]

        # Ensure unique username
        base, counter = username, 1
        while User.query.filter_by(username=username).first():
            username = f"{base}{counter}"
            counter += 1

        if User.query.filter_by(email=email).first():
            errors.append("Email already registered.")
            return errors

        user = User(
            full_name=full_name,
            username=username,
            email=email,
            password_hash=generate_password_hash(password),
            role="employee",
        )
        db.session.add(user)
        db.session.flush()

        emp = Employee(
            user_id=user.id,
            emp_id=Employee.generate_emp_id(),
            department=department,
            designation=designation,
            phone=phone,
            address=address,
            date_joined=date_type.fromisoformat(date_joined) if date_joined else None,
        )
        db.session.add(emp)
    else:
        # Update existing
        employee.user.full_name = full_name
        employee.user.email     = email
        employee.department     = department
        employee.designation    = designation
        employee.phone          = phone
        employee.address        = address
        if date_joined:
            employee.date_joined = date_type.fromisoformat(date_joined)

    db.session.commit()
    return errors
