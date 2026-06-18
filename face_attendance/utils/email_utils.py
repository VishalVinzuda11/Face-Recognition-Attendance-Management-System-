"""
utils/email_utils.py — Optional email notifications (late arrival, absence)
"""
import logging
from flask import current_app

logger = logging.getLogger(__name__)


def send_late_notification(employee_name: str, email: str, check_in_time: str):
    """Send late arrival notification email."""
    _send(
        to=email,
        subject="Late Arrival Notification",
        body=(
            f"Dear {employee_name},\n\n"
            f"This is to inform you that your check-in time was recorded as {check_in_time}, "
            f"which is after the scheduled start time.\n\n"
            f"Please ensure timely attendance.\n\nRegards,\nAttendance System"
        ),
    )


def send_absence_notification(employee_name: str, email: str, absence_date: str):
    """Send absence notification email."""
    _send(
        to=email,
        subject=f"Absence Recorded — {absence_date}",
        body=(
            f"Dear {employee_name},\n\n"
            f"No attendance was recorded for you on {absence_date}.\n"
            f"If this is incorrect please contact HR.\n\nRegards,\nAttendance System"
        ),
    )


def _send(to: str, subject: str, body: str):
    """Internal helper — sends via Flask-Mail if configured."""
    try:
        from flask_mail import Message
        from app import mail  # imported lazily to avoid circular imports
        msg = Message(subject, recipients=[to], body=body)
        mail.send(msg)
        logger.info("Email sent to %s — %s", to, subject)
    except Exception as exc:
        logger.warning("Email send failed (mail not configured?): %s", exc)
