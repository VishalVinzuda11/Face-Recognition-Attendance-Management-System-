"""
models/user.py — User authentication model (Admin & Employee roles)
"""
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from models.database import db, TimestampMixin


class User(UserMixin, db.Model, TimestampMixin):
    __tablename__ = "users"

    id           = db.Column(db.Integer, primary_key=True)
    username     = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email        = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash= db.Column(db.String(256), nullable=False)
    full_name    = db.Column(db.String(120), nullable=False)
    role         = db.Column(db.String(20), default="employee", nullable=False)
    # "admin" or "employee"
    profile_photo= db.Column(db.String(256), default="default.png")
    is_active    = db.Column(db.Boolean, default=True)

    # Relationship: one user can have one employee record
    employee = db.relationship("Employee", backref="user", uselist=False, lazy="joined")

    # ---------- password helpers ----------

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    # ---------- role helpers ----------

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    # ---------- repr ----------

    def __repr__(self):
        return f"<User {self.username} ({self.role})>"

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "full_name": self.full_name,
            "role": self.role,
            "profile_photo": self.profile_photo,
            "is_active": self.is_active,
        }
