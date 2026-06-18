"""
models/attendance.py — Attendance records with IN/OUT tracking
"""
from datetime import datetime, date, time
from models.database import db, TimestampMixin


class Attendance(db.Model, TimestampMixin):
    __tablename__ = "attendance"

    id          = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False, index=True)
    date        = db.Column(db.Date, default=date.today, nullable=False, index=True)
    check_in    = db.Column(db.DateTime)
    check_out   = db.Column(db.DateTime)
    status      = db.Column(db.String(20), default="Present")
    # Status options: Present | Late | Absent | Half-Day | On Leave
    is_late     = db.Column(db.Boolean, default=False)
    method      = db.Column(db.String(20), default="face")
    # Method: face | manual
    notes       = db.Column(db.Text)

    __table_args__ = (
        db.UniqueConstraint("employee_id", "date", name="uq_employee_date"),
        db.Index("ix_attendance_date_emp", "date", "employee_id"),
    )

    # ---------- computed properties ----------

    @property
    def duration_hours(self) -> float | None:
        """Working hours between check-in and check-out."""
        if self.check_in and self.check_out:
            delta = self.check_out - self.check_in
            return round(delta.total_seconds() / 3600, 2)
        return None

    @property
    def check_in_str(self) -> str:
        return self.check_in.strftime("%I:%M %p") if self.check_in else "—"

    @property
    def check_out_str(self) -> str:
        return self.check_out.strftime("%I:%M %p") if self.check_out else "—"

    def __repr__(self):
        return f"<Attendance emp={self.employee_id} date={self.date} status={self.status}>"

    def to_dict(self):
        emp_name = self.employee.user.full_name if self.employee and self.employee.user else ""
        return {
            "id": self.id,
            "employee_id": self.employee_id,
            "emp_id": self.employee.emp_id if self.employee else "",
            "employee_name": emp_name,
            "date": str(self.date),
            "check_in": self.check_in_str,
            "check_out": self.check_out_str,
            "duration_hours": self.duration_hours,
            "status": self.status,
            "is_late": self.is_late,
            "method": self.method,
            "notes": self.notes,
        }
