"""
models/database.py
SQLAlchemy setup + base model with shared helpers.
Structured so swapping SQLite → MySQL/PostgreSQL only
requires changing DATABASE_URL in .env.
"""
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


class TimestampMixin:
    """Adds created_at / updated_at to any model."""
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )


def init_db(app):
    """Initialise the database with the Flask app."""
    db.init_app(app)
    with app.app_context():
        # Import all models so SQLAlchemy knows about them
        from models.user import User          # noqa: F401
        from models.employee import Employee  # noqa: F401
        from models.attendance import Attendance  # noqa: F401
        from models.face_encoding import FaceEncoding  # noqa: F401
        db.create_all()
        _seed_admin(app)


def _seed_admin(app):
    """Create a default admin account if none exists."""
    from models.user import User
    from werkzeug.security import generate_password_hash
    with app.app_context():
        if not User.query.filter_by(role="admin").first():
            admin = User(
                username="admin",
                email="admin@attendance.app",
                password_hash=generate_password_hash("Admin@123"),
                role="admin",
                full_name="System Administrator",
            )
            db.session.add(admin)
            db.session.commit()
            print("✅ Default admin created — email: admin@attendance.app  password: Admin@123")
