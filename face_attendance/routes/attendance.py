"""
routes/attendance.py — View, filter, manual correction, export
"""
from datetime import date, datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models.database import db
from models.attendance import Attendance
from models.employee import Employee
from models.user import User
from utils.auth_utils import admin_required
from utils.export_utils import export_csv, export_excel

attendance_bp = Blueprint("attendance", __name__, url_prefix="/attendance")


@attendance_bp.route("/")
@login_required
def list_attendance():
    # Filter params
    date_from  = request.args.get("date_from", str(date.today()))
    date_to    = request.args.get("date_to",   str(date.today()))
    emp_search = request.args.get("employee",  "").strip()
    status_f   = request.args.get("status",    "")
    page       = request.args.get("page", 1, type=int)

    query = Attendance.query.join(Employee).join(User)

    # Non-admins see only their own records
    if not current_user.is_admin and current_user.employee:
        query = query.filter(Attendance.employee_id == current_user.employee.id)

    try:
        query = query.filter(Attendance.date >= date_from, Attendance.date <= date_to)
    except Exception:
        pass

    if emp_search:
        query = query.filter(User.full_name.ilike(f"%{emp_search}%"))
    if status_f:
        query = query.filter(Attendance.status == status_f)

    records = query.order_by(Attendance.date.desc(), Attendance.check_in.desc()).paginate(
        page=page, per_page=20
    )
    employees = Employee.query.join(User).filter(Employee.is_active == True).all()

    return render_template(
        "attendance/list.html",
        records=records,
        employees=employees,
        date_from=date_from,
        date_to=date_to,
        emp_search=emp_search,
        status_filter=status_f,
    )


@attendance_bp.route("/export/csv")
@login_required
def export_csv_view():
    records = _filtered_records()
    return export_csv(records)


@attendance_bp.route("/export/excel")
@login_required
def export_excel_view():
    records = _filtered_records()
    return export_excel(records)


@attendance_bp.route("/<int:record_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_record(record_id):
    record = Attendance.query.get_or_404(record_id)
    if request.method == "POST":
        f = request.form
        try:
            ci = f.get("check_in", "")
            co = f.get("check_out", "")
            record.check_in  = datetime.strptime(ci, "%Y-%m-%dT%H:%M") if ci else None
            record.check_out = datetime.strptime(co, "%Y-%m-%dT%H:%M") if co else None
            record.status    = f.get("status", record.status)
            record.notes     = f.get("notes", "")
            record.method    = "manual"
            db.session.commit()
            flash("Attendance record updated.", "success")
        except Exception as exc:
            flash(f"Error: {exc}", "danger")
        return redirect(url_for("attendance.list_attendance"))

    return render_template("attendance/edit.html", record=record)


@attendance_bp.route("/<int:record_id>/delete", methods=["POST"])
@admin_required
def delete_record(record_id):
    record = Attendance.query.get_or_404(record_id)
    db.session.delete(record)
    db.session.commit()
    flash("Record deleted.", "warning")
    return redirect(url_for("attendance.list_attendance"))


@attendance_bp.route("/api/employee/<int:employee_id>/history")
@login_required
def api_employee_history(employee_id):
    """Last 30 days history for per-employee chart."""
    from datetime import timedelta
    today = date.today()
    start = today - timedelta(days=29)
    records = (
        Attendance.query
        .filter(
            Attendance.employee_id == employee_id,
            Attendance.date >= start,
        )
        .order_by(Attendance.date)
        .all()
    )
    data = {str(r.date): r.status for r in records}
    return jsonify(data)


# ──────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────

def _filtered_records():
    date_from  = request.args.get("date_from", str(date.today()))
    date_to    = request.args.get("date_to",   str(date.today()))
    emp_search = request.args.get("employee",  "")
    query = Attendance.query.join(Employee).join(User)
    if not current_user.is_admin and current_user.employee:
        query = query.filter(Attendance.employee_id == current_user.employee.id)
    query = query.filter(Attendance.date >= date_from, Attendance.date <= date_to)
    if emp_search:
        query = query.filter(User.full_name.ilike(f"%{emp_search}%"))
    return query.order_by(Attendance.date.desc()).all()
