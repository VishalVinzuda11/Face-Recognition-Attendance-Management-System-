"""
models/employee.py — Extended employee profile
"""
from models.database import db, TimestampMixin


class Employee(db.Model, TimestampMixin):
    __tablename__ = "employees"

    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    emp_id      = db.Column(db.String(20), unique=True, nullable=False)  # e.g. EMP-001
    department  = db.Column(db.String(100), nullable=False)
    designation = db.Column(db.String(100))
    phone       = db.Column(db.String(20))
    address     = db.Column(db.Text)
    date_joined = db.Column(db.Date)
    is_active   = db.Column(db.Boolean, default=True)

    # Relationships
    attendance_records = db.relationship("Attendance", backref="employee", lazy="dynamic")
    face_encodings     = db.relationship("FaceEncoding", backref="employee", lazy="dynamic",
                                         cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Employee {self.emp_id}>"

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "emp_id": self.emp_id,
            "full_name": self.user.full_name if self.user else "",
            "email": self.user.email if self.user else "",
            "department": self.department,
            "designation": self.designation,
            "phone": self.phone,
            "date_joined": str(self.date_joined) if self.date_joined else None,
            "is_active": self.is_active,
            "has_face": self.face_encodings.count() > 0,
        }

    @staticmethod
    def generate_emp_id() -> str:
        """Auto-generate next employee ID."""
        last = Employee.query.order_by(Employee.id.desc()).first()
        num = (last.id + 1) if last else 1
        return f"EMP-{num:04d}"
