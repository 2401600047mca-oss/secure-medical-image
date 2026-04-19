from flask_login import UserMixin # type: ignore
from flask_sqlalchemy import SQLAlchemy # type: ignore
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='doctor') # 'doctor', 'patient', 'admin'
    
    # Doctor specific fields
    title = db.Column(db.String(10))
    full_name = db.Column(db.String(150))
    gender = db.Column(db.String(10))
    contact_info = db.Column(db.String(50))
    email = db.Column(db.String(150), unique=True)
    license_id = db.Column(db.String(50))
    specialization = db.Column(db.String(100))
    
    # Relationships
    # Patients assigned to this doctor
    assigned_patients = db.relationship('Patient', foreign_keys='Patient.doctor_id', backref='assigned_doctor', lazy=True)
    
    # If this User is a Patient, link to their medical record (optional, separate table below is better for data isolation logic)
    # But for simplicity, we link Patient record to a User account via 'patient_user_id' in Patient model.

class EncryptedFile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False)
    original_name = db.Column(db.String(255), nullable=False)
    upload_date = db.Column(db.DateTime, default=datetime.utcnow)
    file_size_bytes = db.Column(db.Integer)
    
    # Who uploaded it? (Usually Doctor)
    uploader_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    uploader = db.relationship('User', backref=db.backref('uploaded_files', lazy=True))
    
    # Which patient does it belong to?
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id'), nullable=True)
    patient = db.relationship('Patient', backref='files')

class Patient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    
    # Link to the Doctor who "owns" or manages this patient record
    doctor_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    
    # Link to the User account for the patient (so they can login to view)
    # This is nullable because a patient record might exist before the patient registers an account
    patient_user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    
    title = db.Column(db.String(10))
    name = db.Column(db.String(150), nullable=False)
    dob = db.Column(db.Date, nullable=False)
    gender = db.Column(db.String(10), nullable=False)
    contact_info = db.Column(db.String(200))
    medical_history = db.Column(db.Text)
    registration_date = db.Column(db.DateTime, default=datetime.utcnow)
