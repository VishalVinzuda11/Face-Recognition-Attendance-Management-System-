"""
utils/export_utils.py — CSV and Excel export for attendance records
"""
import io
import csv
from datetime import date
import pandas as pd
from flask import make_response


def records_to_dataframe(records) -> pd.DataFrame:
    """Convert a list of Attendance ORM objects to a pandas DataFrame."""
    rows = [r.to_dict() for r in records]
    df = pd.DataFrame(rows) if rows else pd.DataFrame(columns=[
        "id", "emp_id", "employee_name", "date",
        "check_in", "check_out", "duration_hours",
        "status", "is_late", "method", "notes",
    ])
    return df


def export_csv(records, filename: str = None) -> "Response":
    """Return a Flask Response with CSV content."""
    df = records_to_dataframe(records)
    output = io.StringIO()
    df.to_csv(output, index=False)
    output.seek(0)
    fname = filename or f"attendance_{date.today()}.csv"
    response = make_response(output.getvalue())
    response.headers["Content-Disposition"] = f"attachment; filename={fname}"
    response.headers["Content-Type"] = "text/csv"
    return response


def export_excel(records, filename: str = None) -> "Response":
    """Return a Flask Response with Excel (.xlsx) content."""
    df = records_to_dataframe(records)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Attendance")
        # Auto-size columns
        ws = writer.sheets["Attendance"]
        for col in ws.columns:
            max_len = max(len(str(cell.value or "")) for cell in col) + 4
            ws.column_dimensions[col[0].column_letter].width = min(max_len, 40)
    output.seek(0)
    fname = filename or f"attendance_{date.today()}.xlsx"
    response = make_response(output.read())
    response.headers["Content-Disposition"] = f"attachment; filename={fname}"
    response.headers["Content-Type"] = (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    return response
