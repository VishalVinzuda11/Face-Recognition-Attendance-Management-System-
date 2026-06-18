"""
routes/reports.py — Daily, weekly, monthly report generation
"""
from datetime import date, timedelta, datetime
from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user
from sqlalchemy import func
from models.database import db
from models.attendance import Attendance
from models.employee import Employee
from models.user import User
from utils.export_utils import export_csv, export_excel

reports_bp = Blueprint("reports", __name__, url_prefix="/reports")


@reports_bp.route("/")
@login_required
def index():
    return render_template("reports/index.html")


@reports_bp.route("/api/daily")
@login_required
def api_daily():
    report_date = request.args.get("date", str(date.today()))
    try:
        d = date.fromisoformat(report_date)
    except ValueError:
        d = date.today()

    total_employees = Employee.query.filter_by(is_active=True).count()
    records = (
        Attendance.query
        .join(Employee).join(User)
        .filter(Attendance.date == d)
        .order_by(User.full_name)
        .all()
    )
    present = [r for r in records if r.status in ("Present", "Late")]
    late    = [r for r in records if r.is_late]
    absent_count = max(0, total_employees - len(present))

    return jsonify({
        "date":           str(d),
        "total":          total_employees,
        "present":        len(present),
        "absent":         absent_count,
        "late":           len(late),
        "records":        [r.to_dict() for r in records],
    })


@reports_bp.route("/api/weekly")
@login_required
def api_weekly():
    """Return day-by-day summary for the week containing `date`."""
    ref_date = request.args.get("date", str(date.today()))
    try:
        d = date.fromisoformat(ref_date)
    except ValueError:
        d = date.today()

    week_start = d - timedelta(days=d.weekday())
    week_end   = week_start + timedelta(days=6)
    total_emp  = Employee.query.filter_by(is_active=True).count()

    days = []
    for i in range(7):
        day = week_start + timedelta(days=i)
        p   = Attendance.query.filter(
            Attendance.date == day,
            Attendance.status.in_(["Present", "Late"]),
        ).count()
        days.append({
            "date":    str(day),
            "label":   day.strftime("%A"),
            "present": p,
            "absent":  max(0, total_emp - p),
        })

    return jsonify({
        "week_start": str(week_start),
        "week_end":   str(week_end),
        "days":       days,
    })


@reports_bp.route("/api/monthly")
@login_required
def api_monthly():
    """Return per-employee monthly summary."""
    year  = request.args.get("year",  date.today().year,  type=int)
    month = request.args.get("month", date.today().month, type=int)

    import calendar
    total_working_days = sum(
        1 for d in range(1, calendar.monthrange(year, month)[1] + 1)
        if datetime(year, month, d).weekday() < 5  # Mon–Fri
    )

    employees = Employee.query.join(User).filter(Employee.is_active == True).all()
    rows = []
    for emp in employees:
        p = Attendance.query.filter(
            Attendance.employee_id == emp.id,
            func.strftime("%Y", Attendance.date) == str(year),
            func.strftime("%m", Attendance.date) == f"{month:02d}",
            Attendance.status.in_(["Present", "Late"]),
        ).count()
        late = Attendance.query.filter(
            Attendance.employee_id == emp.id,
            func.strftime("%Y", Attendance.date) == str(year),
            func.strftime("%m", Attendance.date) == f"{month:02d}",
            Attendance.is_late == True,
        ).count()
        rows.append({
            "emp_id":        emp.emp_id,
            "name":          emp.user.full_name,
            "department":    emp.department,
            "present":       p,
            "absent":        max(0, total_working_days - p),
            "late":          late,
            "attendance_pct": round(p / total_working_days * 100, 1) if total_working_days else 0,
        })

    rows.sort(key=lambda x: x["attendance_pct"], reverse=True)
    return jsonify({
        "year": year, "month": month,
        "total_working_days": total_working_days,
        "rows": rows,
    })


@reports_bp.route("/export/monthly/csv")
@login_required
def export_monthly_csv():
    year  = request.args.get("year",  date.today().year,  type=int)
    month = request.args.get("month", date.today().month, type=int)
    records = Attendance.query.filter(
        func.strftime("%Y", Attendance.date) == str(year),
        func.strftime("%m", Attendance.date) == f"{month:02d}",
    ).all()
    return export_csv(records, filename=f"attendance_{year}_{month:02d}.csv")


@reports_bp.route("/export/monthly/excel")
@login_required
def export_monthly_excel():
    year  = request.args.get("year",  date.today().year,  type=int)
    month = request.args.get("month", date.today().month, type=int)
    records = Attendance.query.filter(
        func.strftime("%Y", Attendance.date) == str(year),
        func.strftime("%m", Attendance.date) == f"{month:02d}",
    ).all()
    return export_excel(records, filename=f"attendance_{year}_{month:02d}.xlsx")
