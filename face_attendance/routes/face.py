"""
routes/face.py — Face registration (enroll) and recognition (mark attendance)
All heavy lifting delegated to utils/face_utils.py
"""
from datetime import datetime, date
from flask import Blueprint, render_template, request, jsonify, current_app
from flask_login import login_required, current_user
from models.database import db
from models.employee import Employee
from models.attendance import Attendance
from models.face_encoding import FaceEncoding
from utils.auth_utils import admin_required
from utils import (
    base64_to_numpy, extract_encoding, identify_face,
    is_duplicate, check_late, FACE_RECOGNITION_AVAILABLE,
)

face_bp = Blueprint("face", __name__, url_prefix="/face")


# ──────────────────────────────────────────────
# Face Registration
# ──────────────────────────────────────────────

@face_bp.route("/register")
@admin_required
def register_page():
    employees = Employee.query.join(
        Employee.user
    ).filter(Employee.is_active == True).all()
    return render_template("face/register.html", employees=employees,
                           face_lib_available=FACE_RECOGNITION_AVAILABLE)


@face_bp.route("/api/enroll", methods=["POST"])
@admin_required
def api_enroll():
    """Receive one face sample (base64 image) + employee_id, store encoding."""
    data        = request.get_json()
    employee_id = data.get("employee_id")
    image_b64   = data.get("image")

    if not employee_id or not image_b64:
        return jsonify({"success": False, "message": "Missing data"}), 400

    if not FACE_RECOGNITION_AVAILABLE:
        return jsonify({"success": False,
                        "message": "face_recognition library not installed."}), 503

    img = base64_to_numpy(image_b64)
    if img is None:
        return jsonify({"success": False, "message": "Could not decode image"}), 400

    encoding = extract_encoding(img)
    if encoding is None:
        return jsonify({"success": False,
                        "message": "No face detected or multiple faces in frame. "
                                   "Please ensure only one face is visible."}), 422

    employee = Employee.query.get(employee_id)
    if not employee:
        return jsonify({"success": False, "message": "Employee not found"}), 404

    # Count existing samples
    existing_count = FaceEncoding.query.filter_by(employee_id=employee_id).count()
    max_samples    = current_app.config.get("FACE_SAMPLES_REQUIRED", 5)

    if existing_count >= max_samples:
        return jsonify({
            "success": False,
            "message": f"Already have {existing_count} samples. Delete first to re-enroll.",
        }), 409

    enc_record = FaceEncoding(employee_id=employee_id, sample_index=existing_count)
    enc_record.set_encoding(encoding)
    db.session.add(enc_record)
    db.session.commit()

    return jsonify({
        "success": True,
        "samples_stored": existing_count + 1,
        "samples_required": max_samples,
        "message": f"Sample {existing_count + 1}/{max_samples} captured!",
    })


@face_bp.route("/api/delete-encodings/<int:employee_id>", methods=["DELETE"])
@admin_required
def api_delete_encodings(employee_id):
    """Delete all face encodings for an employee (to re-enroll)."""
    deleted = FaceEncoding.query.filter_by(employee_id=employee_id).delete()
    db.session.commit()
    return jsonify({"success": True, "deleted": deleted})


@face_bp.route("/api/encoding-status/<int:employee_id>")
@login_required
def api_encoding_status(employee_id):
    count = FaceEncoding.query.filter_by(employee_id=employee_id).count()
    max_s = current_app.config.get("FACE_SAMPLES_REQUIRED", 5)
    return jsonify({"samples": count, "required": max_s, "enrolled": count >= max_s})


# ──────────────────────────────────────────────
# Attendance Marking via Face Recognition
# ──────────────────────────────────────────────

@face_bp.route("/mark")
@login_required
def mark_page():
    return render_template("face/mark.html",
                           face_lib_available=FACE_RECOGNITION_AVAILABLE)


@face_bp.route("/api/recognize", methods=["POST"])
@login_required
def api_recognize():
    """
    Receive a frame (base64), identify the employee, mark attendance.
    Returns JSON result consumed by face_capture.js.
    """
    data      = request.get_json()
    image_b64 = data.get("image")

    if not FACE_RECOGNITION_AVAILABLE:
        return jsonify({"success": False,
                        "message": "face_recognition library not installed on server."}), 503

    if not image_b64:
        return jsonify({"success": False, "message": "No image received"}), 400

    img = base64_to_numpy(image_b64)
    if img is None:
        return jsonify({"success": False, "message": "Could not decode frame"}), 400

    from utils.face_utils import extract_encoding as _extract
    encoding = _extract(img)
    if encoding is None:
        return jsonify({
            "success": False,
            "face_detected": False,
            "message": "No face detected. Please look directly at the camera.",
        })

    tolerance  = current_app.config.get("FACE_RECOGNITION_TOLERANCE", 0.55)
    employee_id, confidence = identify_face(encoding, tolerance=tolerance)

    if employee_id is None:
        return jsonify({
            "success": False,
            "face_detected": True,
            "message": f"Face not recognised (confidence too low). Please re-enroll.",
        })

    employee = Employee.query.get(employee_id)
    if not employee:
        return jsonify({"success": False, "message": "Employee record missing"}), 500

    # Duplicate prevention
    window = current_app.config.get("DUPLICATE_WINDOW_MINUTES", 30)
    if is_duplicate(employee_id, window):
        return jsonify({
            "success": False,
            "face_detected": True,
            "already_marked": True,
            "employee_name": employee.user.full_name,
            "message": f"Attendance already marked for {employee.user.full_name} "
                       f"within the last {window} minutes.",
        })

    # Mark attendance
    now         = datetime.now()
    today       = date.today()
    work_start  = current_app.config.get("WORK_START_TIME", "09:30")
    late        = check_late(now, work_start)

    record = Attendance.query.filter_by(employee_id=employee_id, date=today).first()

    if record is None:
        # First check-in of the day
        record = Attendance(
            employee_id=employee_id,
            date=today,
            check_in=now,
            status="Late" if late else "Present",
            is_late=late,
            method="face",
        )
        db.session.add(record)
        action = "Check-In"
    else:
        # Update check-out
        record.check_out = now
        action = "Check-Out"

    db.session.commit()

    # Optional: send late notification
    if late and action == "Check-In":
        try:
            from utils.email_utils import send_late_notification
            send_late_notification(
                employee.user.full_name,
                employee.user.email,
                now.strftime("%I:%M %p"),
            )
        except Exception:
            pass

    return jsonify({
        "success":       True,
        "face_detected": True,
        "employee_name": employee.user.full_name,
        "emp_id":        employee.emp_id,
        "department":    employee.department,
        "action":        action,
        "time":          now.strftime("%I:%M:%S %p"),
        "is_late":       late,
        "confidence":    confidence,
        "message":       f"✅ {action} recorded for {employee.user.full_name}!",
    })
