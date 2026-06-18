"""
routes/dashboard.py — Main dashboard with stats and chart data
"""
from datetime import date, timedelta, datetime
from flask import Blueprint, render_template, jsonify
from flask_login import login_required, current_user
from sqlalchemy import func
from models.database import db
from models.employee import Employee
from models.attendance import Attendance
from models.user import User

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
@dashboard_bp.route("/dashboard")
@login_required
def index():
    today     = date.today()
    stats     = _get_stats(today)
    return render_template("dashboard/index.html", stats=stats, today=today)


@dashboard_bp.route("/api/dashboard/stats")
@login_required
def api_stats():
    today = date.today()
    return jsonify(_get_stats(today))


@dashboard_bp.route("/api/dashboard/weekly-chart")
@login_required
def api_weekly_chart():
    """Return attendance counts for last 7 days — for Chart.js."""
    today  = date.today()
    labels, present, absent, late = [], [], [], []

    for i in range(6, -1, -1):
        d = today - timedelta(days=i)
        labels.append(d.strftime("%a %d"))
        total_emp = Employee.query.filter_by(is_active=True).count()

        p = Attendance.query.filter(
            Attendance.date == d,
            Attendance.status.in_(["Present", "Late"]),
        ).count()
        la = Attendance.query.filter(
            Attendance.date == d,
            Attendance.status == "Late",
        ).count()
        ab = max(0, total_emp - p)

        present.append(p)
        late.append(la)
        absent.append(ab)

    return jsonify({"labels": labels, "present": present, "absent": absent, "late": late})


@dashboard_bp.route("/api/dashboard/monthly-chart")
@login_required
def api_monthly_chart():
    """Return week-by-week attendance rate for the current month."""
    today  = date.today()
    start  = today.replace(day=1)
    weeks  = {}

    current = start
    while current <= today:
        week_num = (current.day - 1) // 7 + 1
        label    = f"Week {week_num}"
        if label not in weeks:
            weeks[label] = {"present": 0, "absent": 0}
        count = Attendance.query.filter(
            Attendance.date == current,
            Attendance.status.in_(["Present", "Late"]),
        ).count()
        weeks[label]["present"] += count
        total_emp = Employee.query.filter_by(is_active=True).count()
        weeks[label]["absent"]  += max(0, total_emp - count)
        current += timedelta(days=1)

    labels  = list(weeks.keys())
    present = [weeks[l]["present"] for l in labels]
    absent  = [weeks[l]["absent"]  for l in labels]
    return jsonify({"labels": labels, "present": present, "absent": absent})


# ──────────────────────────────────────────────
# Internal helpers
# ──────────────────────────────────────────────

def _get_stats(today: date) -> dict:
    total_employees  = Employee.query.filter_by(is_active=True).count()
    today_present    = Attendance.query.filter(
        Attendance.date == today,
        Attendance.status.in_(["Present", "Late"]),
    ).count()
    today_late       = Attendance.query.filter(
        Attendance.date == today,
        Attendance.is_late == True,
    ).count()
    today_absent     = max(0, total_employees - today_present)

    # Weekly (Mon–Sun of current week)
    weekday  = today.weekday()
    week_start = today - timedelta(days=weekday)
    weekly_present = Attendance.query.filter(
        Attendance.date >= week_start,
        Attendance.date <= today,
        Attendance.status.in_(["Present", "Late"]),
    ).count()

    # Monthly
    month_start = today.replace(day=1)
    monthly_present = Attendance.query.filter(
        Attendance.date >= month_start,
        Attendance.date <= today,
        Attendance.status.in_(["Present", "Late"]),
    ).count()

    # Recent activity (last 5 check-ins today)
    recent = (
        Attendance.query
        .filter(Attendance.date == today)
        .order_by(Attendance.check_in.desc())
        .limit(5)
        .all()
    )

    return {
        "total_employees":  total_employees,
        "today_present":    today_present,
        "today_absent":     today_absent,
        "today_late":       today_late,
        "weekly_present":   weekly_present,
        "monthly_present":  monthly_present,
        "recent_activity":  [r.to_dict() for r in recent],
    }
