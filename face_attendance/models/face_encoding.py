"""
models/face_encoding.py — Stores face encodings as serialised numpy arrays
"""
import pickle
import numpy as np
from models.database import db, TimestampMixin


class FaceEncoding(db.Model, TimestampMixin):
    __tablename__ = "face_encodings"

    id          = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False, index=True)
    encoding    = db.Column(db.LargeBinary, nullable=False)  # pickled numpy array (128-d)
    sample_index= db.Column(db.Integer, default=0)           # which sample (0..N)

    def set_encoding(self, encoding_array: np.ndarray):
        """Serialise and store a face_recognition encoding."""
        self.encoding = pickle.dumps(encoding_array)

    def get_encoding(self) -> np.ndarray:
        """Deserialise and return the numpy encoding."""
        return pickle.loads(self.encoding)

    def __repr__(self):
        return f"<FaceEncoding emp={self.employee_id} sample={self.sample_index}>"
