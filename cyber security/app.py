from flask import Flask, render_template, request, redirect, url_for, send_file, flash, abort, session # type: ignore
import os
import json
from io import BytesIO
from werkzeug.utils import secure_filename # type: ignore
from werkzeug.security import generate_password_hash, check_password_hash # type: ignore
from flask_login import LoginManager, login_user, logout_user, login_required, current_user # type: ignore
from flask_mail import Mail, Message # type: ignore
from utils.encryption import AESCipher # type: ignore
from utils.watermarking import WatermarkManager # type: ignore
from utils.pdf_generator import generate_medical_report # type: ignore
import uuid
import random
import string
from models import db, User, EncryptedFile, Patient # type: ignore
from datetime import datetime
from functools import wraps

# Initialize Flask App
app = Flask(__name__)
app.secret_key = 'super-secure-secret-key-change-in-production' 
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

from dotenv import load_dotenv # type: ignore
load_dotenv()

# Email Configuration
app.config['MAIL_SERVER'] = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
app.config['MAIL_PORT'] = int(os.environ.get('MAIL_PORT', 587))
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = os.environ.get('MAIL_USERNAME', 'cybermedtest123@gmail.com')
app.config['MAIL_PASSWORD'] = os.environ.get('MAIL_PASSWORD', 'your_app_password_here')
app.config['MAIL_DEFAULT_SENDER'] = os.environ.get('MAIL_USERNAME', 'cybermedtest123@gmail.com')

# Initialize DB, Login, and Mail
db.init_app(app)
mail = Mail(app)
login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- Role Based Access Control ---
def role_required(*roles):
    def wrapper(f):
        @wraps(f)
        def decorated_view(*args, **kwargs):
            if not current_user.is_authenticated:
                return login_manager.unauthorized()
            if current_user.role not in roles:
                flash("Access Denied: You do not have permission to view this page.")
                return redirect(url_for('index'))
            return f(*args, **kwargs)
        return decorated_view
    return wrapper

# Ensure database tables exist
with app.app_context():
    db.create_all()
    
    # Create default Admin if not exists
    if not User.query.filter_by(username='admin').first():
        admin = User(
            username='admin',
            password=generate_password_hash('admin123'),
            role='admin',
            full_name='System Administrator',
            email='admin@cybermed.com'
        )
        db.session.add(admin)
        db.session.commit()
        print("Default Admin created: admin / admin123")

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/create_account', methods=['GET', 'POST'])
def create_account():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        email = request.form.get('email')
        full_name = request.form.get('full_name')
        
        # Check if already registered
        if User.query.filter_by(username=username).first() or User.query.filter_by(email=email).first():
            flash('Identifier already registered in grid.')
            return redirect(url_for('create_account'))
            
        hashed_pw = generate_password_hash(password)
        new_user = User(username=username, password=hashed_pw, email=email, full_name=full_name, role='patient')
        db.session.add(new_user)
        db.session.commit()
        
        flash('Node Initialized successfully. You may now authenticate.')
        return redirect(url_for('login'))
        
    return render_template('create_account.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password, password):
            login_user(user)
            if user.role == 'doctor':
                return redirect(url_for('doctor_dashboard'))
            elif user.role == 'patient':
                return redirect(url_for('patient_dashboard'))
            elif user.role == 'admin':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('index'))
        else:
            flash('Invalid username or password.')
    return render_template('login.html')

@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        username = request.form.get('username')
        user = User.query.filter_by(username=username).first()
        if user:
            return redirect(url_for('verify_identity', username=username))
        else:
            flash("Username not found.")
    return render_template('forgot_password.html')

def generate_otp():
    return ''.join(random.choices(string.digits, k=6))

@app.route('/verify_identity/<username>', methods=['GET', 'POST'])
def verify_identity(username):
    user = User.query.filter_by(username=username).first_or_404()
    if request.method == 'POST':
        verification_field = request.form.get('verification_field')
        
        is_verified = False
        if user.role in ['doctor', 'admin'] and user.email == verification_field:
            is_verified = True
        elif user.role == 'patient' and user.contact_info == verification_field:
            is_verified = True
            
        if is_verified:
            # Generate OTP
            otp = generate_otp()
            # In a real app, store this securely in session or DB
            session['reset_otp'] = otp
            session['reset_username'] = username
            
            # Send OTP via email (assuming patient's contact_info might be an email for this example
            # or we just simulate sending it if it's a phone number)
            email_to_send = user.email if user.role in ['doctor', 'admin'] else verification_field
            
            if '@' in email_to_send:
                try:
                    msg = Message('Password Reset OTP', recipients=[email_to_send])
                    msg.body = f'Your OTP for CyberMed password reset is: {otp}. It is valid for this session.'
                    mail.send(msg)
                    flash(f"An OTP has been sent to your email: {email_to_send}", 'success')
                except Exception as e:
                    print(f"Failed to send email: {e}")
                    flash(f"Error sending email. Please make sure your .env has valid gmail credentials. Reason: {str(e)}", 'error')
            else:
                 flash(f"Account does not have an email address associated with it.", 'error')
                 
            return redirect(url_for('verify_otp', username=username))
        else:
            flash("Identity verification failed. Information does not match our records.")
            
    return render_template('verify_identity.html', user=user)

@app.route('/verify_otp/<username>', methods=['GET', 'POST'])
def verify_otp(username):
    if 'reset_otp' not in session or session.get('reset_username') != username:
        flash("Session expired or invalid. Please start over.")
        return redirect(url_for('forgot_password'))
        
    if request.method == 'POST':
        entered_otp = request.form.get('otp')
        if entered_otp == session.get('reset_otp'):
            return redirect(url_for('reset_password', username=username))
        else:
            flash("Invalid OTP. Please try again.")
            
    return render_template('verify_otp.html', username=username)

@app.route('/reset_password/<username>', methods=['GET', 'POST'])
def reset_password(username):
    user = User.query.filter_by(username=username).first_or_404()
    if request.method == 'POST':
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        if new_password == confirm_password:
            user.password = generate_password_hash(new_password)
            db.session.commit()
            
            # Clear session
            session.pop('reset_otp', None)
            session.pop('reset_username', None)
            
            flash("Password reset successfully. You can now login.")
            return redirect(url_for('login'))
        else:
            flash("Passwords do not match.")
    return render_template('reset_password.html', username=username)

@app.route('/register', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def register():
    # Registration for DOCTORS only. Only Admins can register doctors.
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        full_name = request.form.get('full_name')
        title = request.form.get('title')
        gender = request.form.get('gender')
        contact_info = request.form.get('contact_info')
        email = request.form.get('email')
        license_id = request.form.get('license_id')
        specialization = request.form.get('specialization')
        
        user = User.query.filter_by(username=username).first()
        if user:
            flash('Username already exists.')
            return redirect(url_for('register'))
            
        new_user = User(
            username=username, 
            password=generate_password_hash(password),
            role='doctor', # Role is Doctor
            title=title,
            full_name=full_name,
            gender=gender,
            contact_info=contact_info,
            email=email,
            license_id=license_id,
            specialization=specialization
        )
        db.session.add(new_user)
        db.session.commit()
        
        flash('Doctor Account created successfully!')
        return redirect(url_for('admin_dashboard'))
        
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

# --- Doctor Routes ---

@app.route('/doctor/dashboard')
@login_required
@role_required('doctor')
def doctor_dashboard():
    # Only show patients assigned to this doctor
    patients = Patient.query.filter_by(doctor_id=current_user.id).order_by(Patient.registration_date.desc()).all()
    total_patients = len(patients)
    # Only show files uploaded by this doctor
    all_uploads = EncryptedFile.query.filter_by(uploader_id=current_user.id).all()
    total_uploads = len(all_uploads)
    recent_uploads = EncryptedFile.query.filter_by(uploader_id=current_user.id).order_by(EncryptedFile.upload_date.desc()).limit(5).all()
    
    return render_template('doctor_dashboard.html', 
                           patients=patients, 
                           recent_uploads=recent_uploads,
                           total_patients=total_patients,
                           total_uploads=total_uploads,
                           role='doctor')

@app.route('/register_patient', methods=['GET', 'POST'])
@login_required
@role_required('doctor')
def register_patient():
    if request.method == 'POST':
        custom_id = request.form.get('id')
        title = request.form.get('title')
        name = request.form.get('name')
        dob_str = request.form.get('dob')
        gender = request.form.get('gender')
        contact_info = request.form.get('contact_info')
        medical_history = request.form.get('medical_history')
        # Optional: create login for patient
        create_login = request.form.get('create_login')
        username = request.form.get('username')
        password = request.form.get('password')

        if custom_id:
            try:
                val_id = int(custom_id)
                existing = Patient.query.get(val_id)
                if existing:
                    flash(f'Patient ID {val_id} already exists.')
                    return redirect(request.url)
            except ValueError:
                flash('Invalid Patient ID Format (Must be a number).')
                return redirect(request.url)

        try:
            dob = datetime.strptime(dob_str, '%Y-%m-%d').date()
            
            # Create Patient Record linked to Doctor
            new_patient = Patient(
                doctor_id=current_user.id,
                title=title,
                name=name,
                dob=dob,
                gender=gender,
                contact_info=contact_info,
                medical_history=medical_history
            )

            if custom_id:
                new_patient.id = int(custom_id)
            
            # If login requested, create User account for patient
            if create_login and username and password:
                existing_user = User.query.filter_by(username=username).first()
                if existing_user:
                    flash("Username for patient login already exists. Patient registered without login.")
                else:
                    patient_user = User(
                        username=username,
                        password=generate_password_hash(password),
                        role='patient',
                        full_name=name,
                        contact_info=contact_info,
                        gender=gender
                    )
                    db.session.add(patient_user)
                    db.session.flush() # get ID
                    new_patient.patient_user_id = patient_user.id

            db.session.add(new_patient)
            db.session.commit()
            flash(f'Patient {name} registered successfully!')
            return redirect(url_for('doctor_dashboard'))
        except ValueError:
            flash('Invalid Date format.')
        except Exception as e:
            flash(f'Error registering patient: {str(e)}')
            
    return render_template('register_patient.html')

@app.route('/patients') 
@login_required
@role_required('doctor')
def list_patients():
    search_query = request.args.get('q')
    query = Patient.query.filter_by(doctor_id=current_user.id)
    
    if search_query:
        search_term = f"%{search_query}%"
        conditions = (Patient.name.like(search_term)) | (Patient.contact_info.like(search_term))
        
        if search_query.isdigit():
            conditions = conditions | (Patient.id == int(search_query))
            
        query = query.filter(conditions)
        
    patients = query.all()
    return render_template('patients.html', patients=patients, search_query=search_query)

@app.route('/patient/edit/<int:patient_id>', methods=['GET', 'POST'])
@login_required
@role_required('doctor')
def edit_patient(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    if patient.doctor_id != current_user.id:
        flash("Unauthorized access.")
        return redirect(url_for('doctor_dashboard'))

    if request.method == 'POST':
        patient.title = request.form.get('title')
        patient.name = request.form.get('name')
        patient.gender = request.form.get('gender')
        patient.contact_info = request.form.get('contact_info')
        patient.medical_history = request.form.get('medical_history')
        
        dob_str = request.form.get('dob')
        try:
            patient.dob = datetime.strptime(dob_str, '%Y-%m-%d').date()
        except ValueError:
            flash('Invalid Date format.')
            return redirect(request.url)

        db.session.commit()
        flash('Patient details updated successfully.')
        return redirect(url_for('list_patients'))

    return render_template('edit_patient.html', patient=patient)

@app.route('/patient/delete/<int:patient_id>', methods=['POST'])
@login_required
@role_required('doctor')
def delete_patient(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    if patient.doctor_id != current_user.id:
        flash("Unauthorized access.")
        return redirect(url_for('doctor_dashboard'))

    # Unlink files before deleting patient to avoid foreign key constraints issues
    # or unexpected cascading if not configured.
    # We keep the files but remove the patient association.
    for file in patient.files:
        file.patient_id = None
    
    db.session.delete(patient)
    db.session.commit()
    flash('Patient deleted successfully.')
    return redirect(url_for('list_patients'))

@app.route('/files')
@app.route('/files/<int:patient_id>')
@login_required
@role_required('doctor')
def list_files(patient_id=None):
    if patient_id:
        patient = Patient.query.get_or_404(patient_id)
        if patient.doctor_id != current_user.id:
            flash("Unauthorized access.")
            return redirect(url_for('doctor_dashboard'))
        files = EncryptedFile.query.filter_by(patient_id=patient_id).order_by(EncryptedFile.upload_date.desc()).all()
        return render_template('files.html', files=files, filtered_patient=patient)
    else:
        files = EncryptedFile.query.filter_by(uploader_id=current_user.id).order_by(EncryptedFile.upload_date.desc()).all()
        return render_template('files.html', files=files, filtered_patient=None)

@app.route('/patient/download_record/<int:patient_id>')
@login_required
@role_required('doctor')
def download_patient(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    if patient.doctor_id != current_user.id:
        abort(403)
    
    from reportlab.lib.pagesizes import letter # type: ignore
    from reportlab.pdfgen import canvas # type: ignore
    
    # Generate a temporary PDF
    full_hex = uuid.uuid4().hex
    temp_pdf = os.path.join(app.config['UPLOAD_FOLDER'], f"temp_record_{full_hex}.pdf")
    wm_pdf = os.path.join(app.config['UPLOAD_FOLDER'], f"wm_record_{full_hex}.pdf")
    
    branding_logo = os.path.join(app.static_folder, 'images', 'official_logo.png')
    watermark_symbol = os.path.join(app.static_folder, 'images', 'watermark_symbol.png')
    
    generate_medical_report(patient, current_user, branding_logo, temp_pdf)
    
    # Apply security watermark
    watermarker = WatermarkManager()
    visible_text = f"CONFIDENTIAL DATA ARCHIVE - {current_user.username}"
    success = watermarker.add_pdf_watermark(temp_pdf, visible_text, wm_pdf, opacity=0.15, logo_path=watermark_symbol)
    file_to_send = wm_pdf if success else temp_pdf
    
    with open(file_to_send, 'rb') as f:
        pdf_data = f.read()
        
    if os.path.exists(temp_pdf): os.remove(temp_pdf)
    if os.path.exists(wm_pdf): os.remove(wm_pdf)
    
    mem = BytesIO()
    mem.write(pdf_data)
    mem.seek(0)
    
    return send_file(
        mem, 
        as_attachment=True, 
        download_name=f"patient_{patient.id}_record.pdf", 
        mimetype='application/pdf'
    )

@app.route('/patient/send_record_otp/<int:patient_id>')
@login_required
@role_required('doctor')
def send_record_otp(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    if patient.doctor_id != current_user.id:
        abort(403)
        
    otp = generate_otp()
    session['record_otp'] = otp
    session['record_patient_id'] = patient_id
    
    email_to_send = current_user.email
    
    if email_to_send and '@' in email_to_send:
        try:
            msg = Message('OTP for Medical Record Access', recipients=[email_to_send])
            msg.body = f'Your OTP to email the medical record of {patient.name} is: {otp}.'
            mail.send(msg)
            flash(f"An OTP has been sent to your email: {email_to_send}")
        except Exception as e:
            print(f"Failed to send email: {e}")
            flash(f"Simulation Mode: Actual email sending failed. Your test OTP is: {otp}")
    else:
         flash(f"Simulation Mode: No email found. Your test OTP is: {otp}")
         
    return redirect(url_for('verify_record_otp', patient_id=patient_id))

@app.route('/patient/verify_record_otp/<int:patient_id>', methods=['GET', 'POST'])
@login_required
@role_required('doctor')
def verify_record_otp(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    if patient.doctor_id != current_user.id:
         abort(403)
         
    if 'record_otp' not in session or str(session.get('record_patient_id')) != str(patient_id):
        flash("Session expired or invalid. Please request a new OTP.")
        return redirect(url_for('list_patients'))
        
    if request.method == 'POST':
        entered_otp = request.form.get('otp')
        if entered_otp == session.get('record_otp'):
            session.pop('record_otp', None)
            session.pop('record_patient_id', None)
            
            from reportlab.lib.pagesizes import letter # type: ignore
            from reportlab.pdfgen import canvas # type: ignore
            
            full_hex = uuid.uuid4().hex
            temp_pdf = os.path.join(app.config['UPLOAD_FOLDER'], f"temp_record_{full_hex}.pdf")
            wm_pdf = os.path.join(app.config['UPLOAD_FOLDER'], f"wm_record_{full_hex}.pdf")
            
            branding_logo = os.path.join(app.static_folder, 'images', 'official_logo.png')
            watermark_symbol = os.path.join(app.static_folder, 'images', 'watermark_symbol.png')
            
            generate_medical_report(patient, current_user, branding_logo, temp_pdf)
            
            watermarker = WatermarkManager()
            visible_text = f"SECURE TRANSMISSION - {current_user.username}"
            success = watermarker.add_pdf_watermark(temp_pdf, visible_text, wm_pdf, opacity=0.15, logo_path=watermark_symbol)
            file_to_send = wm_pdf if success else temp_pdf
            
            with open(file_to_send, 'rb') as f:
                pdf_data = f.read()
                
            if os.path.exists(temp_pdf): os.remove(temp_pdf)
            if os.path.exists(wm_pdf): os.remove(wm_pdf)
            
            email_to = current_user.email
            if email_to and '@' in email_to:
                try:
                    msg = Message(f"Medical Record: {patient.name}", recipients=[email_to])
                    msg.body = f"Please find attached the medical record requested for patient {patient.name}."
                    msg.attach(f"patient_{patient.id}_record.pdf", "application/pdf", pdf_data)
                    mail.send(msg)
                    flash(f"Secure record has been emailed to {email_to}")
                except Exception as e:
                    print(f"Failed to email record: {e}")
                    flash(f"Failed to email record. Simulation Mode or Network Error. Error: {e}")
            else:
                flash("No valid email address found to send the record to.")
                
            return redirect(url_for('list_patients'))
        else:
            flash("Invalid OTP. Please try again.")
            
    return render_template('verify_record_otp.html', patient=patient)

@app.route('/upload', methods=['GET', 'POST'])
@login_required 
@role_required('doctor')
def upload_file():
    if request.method == 'POST':
        if 'image' not in request.files:
            flash('No file part')
            return redirect(request.url)
        
        file = request.files['image']
        patient_id = request.form.get('patient_id')
        secret_key = request.form.get('secret_key')
        
        if not patient_id:
            flash("Please select a patient.")
            return redirect(request.url)
            
        # Verify patient belongs to doctor
        patient = Patient.query.get(patient_id)
        if not patient or patient.doctor_id != current_user.id:
            flash("Invalid patient selection.")
            return redirect(request.url)

        if file and secret_key:
            filename = secure_filename(file.filename)
            # Use hex to get string representation without hyphens
            full_hex: str = uuid.uuid4().hex
            unique_id = full_hex[:8] # type: ignore
            
            temp_path = os.path.join(app.config['UPLOAD_FOLDER'], f"temp_{unique_id}_{filename}")
            file.save(temp_path)
            
            # --- Determine File Type ---
            ext = os.path.splitext(filename)[1].lower()
            is_image = ext in ['.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.webp']
            
            # File to be encrypted (default is temp_path unless processed)
            source_for_encryption = temp_path
            
            # Paths for potential generated images to cleanup
            # Use original extension for watermarked files to preserve format (JPG/PNG/PDF/DOCX)
            wm_ext = ext
            visible_wm_path = os.path.join(app.config['UPLOAD_FOLDER'], f"vis_{unique_id}{wm_ext}")
            final_wm_path = os.path.join(app.config['UPLOAD_FOLDER'], f"wm_{unique_id}{wm_ext}")
            
            # Common watermark text for all formats
            visible_text = f"Patient ID: {patient.id}"
            
            watermarking_attempted = False
            watermarking_success = False

            # Security watermark symbol (Caduceus)
            logo_path = os.path.join(app.static_folder, 'images', 'watermark_symbol.png')
            
            try:
                watermarker = WatermarkManager(key=secret_key)
                
                if is_image:
                    watermarking_attempted = True
                    # Image: Visible + Invisible Watermark
                    success_vis = watermarker.add_visible_watermark(temp_path, visible_text, visible_wm_path, logo_path=logo_path)
                    success_inv = False
                    if success_vis:
                        success_inv = watermarker.embed_invisible_watermark(visible_wm_path, visible_text, final_wm_path)
                        
                    if success_inv:
                        source_for_encryption = final_wm_path
                        watermarking_success = True
                    elif success_vis:
                        source_for_encryption = visible_wm_path
                        watermarking_success = True
                        
                elif ext == '.pdf':
                    watermarking_attempted = True
                    # PDF: Overlay Watermark
                    success_pdf = watermarker.add_pdf_watermark(temp_path, visible_text, final_wm_path, opacity=0.3, logo_path=logo_path)
                    if success_pdf:
                        source_for_encryption = final_wm_path
                        watermarking_success = True
                        
                elif ext == '.docx':
                    watermarking_attempted = True
                    # DOCX: Header Watermark
                    success_docx = watermarker.add_docx_watermark(temp_path, visible_text, final_wm_path)
                    if success_docx:
                        source_for_encryption = final_wm_path
                        watermarking_success = True
                
            except Exception as e:
                # If fail, we proceed with original temp_path (for encryption)
                pass # logging handled by context
            
            # Encrypt
            cipher = AESCipher(secret_key)
            try:
                with open(source_for_encryption, 'rb') as f:
                    file_data = f.read()
                
                encrypted_data = cipher.encrypt(file_data)
                encrypted_filename = f"enc_{unique_id}_{filename}.bin"
                encrypted_path = os.path.join(app.config['UPLOAD_FOLDER'], encrypted_filename)
                
                with open(encrypted_path, 'wb') as f:
                    f.write(encrypted_data)
                
                new_file = EncryptedFile(
                    filename=encrypted_filename,
                    original_name=filename,
                    file_size_bytes=len(encrypted_data),
                    uploader_id=current_user.id,
                    patient_id=patient.id
                )
                db.session.add(new_file)
                db.session.commit()
                
                # Cleanup
                if os.path.exists(temp_path): os.remove(temp_path)
                if os.path.exists(visible_wm_path): os.remove(visible_wm_path)
                if os.path.exists(final_wm_path): os.remove(final_wm_path)
                
                if watermarking_attempted and watermarking_success:
                    flash(f'File securely watermarked, encrypted, and uploaded for patient {patient.name}.')
                elif watermarking_attempted and not watermarking_success:
                     flash(f'File encrypted and uploaded for patient {patient.name} (Watermarking failed/skipped, saved original).')
                else:
                     flash(f'File encrypted and uploaded for patient {patient.name}.')
                
                return redirect(url_for('doctor_dashboard'))
                
            except Exception as e:
                flash(f"Encryption failed: {str(e)}")
                return redirect(request.url)

    # Only show doctor's patients in dropdown
    patients = Patient.query.filter_by(doctor_id=current_user.id).all()
    return render_template('upload.html', patients=patients)

# --- Admin Routes ---

@app.route('/admin/dashboard')
@login_required
@role_required('admin')
def admin_dashboard():
    # Admin Stats
    total_doctors = User.query.filter_by(role='doctor').count()
    total_patients_files = Patient.query.count()
    total_files = EncryptedFile.query.count()
    
    users = User.query.all()
    all_patients = Patient.query.all() # Fetch all patient records
    all_files = EncryptedFile.query.all() # Fetch all encrypted files
    
    return render_template('dashboard.html', 
                           role='admin', 
                           users=users, 
                           all_patients=all_patients,
                           all_files=all_files,
                           total_doctors=total_doctors,
                           total_patients=total_patients_files,
                           total_files=total_files)

@app.route('/admin/doctors')
@login_required
@role_required('admin')
def list_doctors():
    doctors = User.query.filter_by(role='doctor').order_by(User.id.desc()).all()
    return render_template('doctors.html', doctors=doctors)

@app.route('/admin/doctor/edit/<int:doctor_id>', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def edit_doctor(doctor_id):
    doctor = User.query.get_or_404(doctor_id)
    if doctor.role != 'doctor':
        flash('Invalid selection. User is not a doctor.')
        return redirect(url_for('admin_dashboard'))

    if request.method == 'POST':
        doctor.title = request.form.get('title')
        doctor.full_name = request.form.get('full_name')
        doctor.gender = request.form.get('gender')
        doctor.contact_info = request.form.get('contact_info')
        doctor.email = request.form.get('email')
        doctor.license_id = request.form.get('license_id')
        doctor.specialization = request.form.get('specialization')
        
        try:
            db.session.commit()
            flash(f'Doctor {doctor.username} updated successfully.')
            return redirect(url_for('admin_dashboard'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating doctor: {e}')
    
    return render_template('edit_doctor.html', doctor=doctor)

@app.route('/admin/user/delete/<int:user_id>', methods=['POST'])
@login_required
@role_required('admin')
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    
    if user.id == current_user.id:
        flash("You cannot delete your own admin account.")
        return redirect(url_for('admin_dashboard'))
        
    if user.role == 'doctor':
        # Check for assigned patients
        patient_count = Patient.query.filter_by(doctor_id=user.id).count()
        if patient_count > 0:
            flash(f"Cannot delete Doctor {user.username}. They have {patient_count} assigned patients. Reassign or delete patients first.")
            return redirect(url_for('admin_dashboard'))
            
        # Check for uploaded files
        file_count = EncryptedFile.query.filter_by(uploader_id=user.id).count()
        if file_count > 0:
            flash(f"Cannot delete Doctor {user.username}. They have uploaded {file_count} files. Delete files first.")
            return redirect(url_for('admin_dashboard'))
            
    try:
        # If user is a patient, unlink from Patient records (or delete them?)
        # Similar logic might be needed if they have uploaded files, etc.
        # For now, strict deletion.
        db.session.delete(user)
        db.session.commit()
        flash(f'User {user.username} deleted successfully.')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting user: {str(e)}')
        
    return redirect(url_for('admin_dashboard'))

# --- Patient Routes ---

@app.route('/patient/dashboard')
@login_required
@role_required('patient')
def patient_dashboard():
    # Find the patient record linked to this user
    patient_record = Patient.query.filter_by(patient_user_id=current_user.id).first()
    
    if not patient_record:
        flash("No medical record found linked to your account.")
        return render_template('dashboard.html', role='patient', files=[])

    # Show files linked to this patient record
    files = EncryptedFile.query.filter_by(patient_id=patient_record.id).order_by(EncryptedFile.upload_date.desc()).all()
    return render_template('dashboard.html', role='patient', files=files, patient=patient_record)

# --- Shared/General Routes ---

@app.route('/delete_file/<int:file_id>', methods=['POST'])
@login_required
@role_required('doctor')
def delete_file(file_id):
    file_record = EncryptedFile.query.get_or_404(file_id)
    
    # Validation: Only uploader can delete
    if file_record.uploader_id != current_user.id:
        flash("Unauthorized action.")
        return redirect(url_for('doctor_dashboard'))
    
    # Try to remove the file from disk
    try:
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], file_record.filename)
        if os.path.exists(file_path):
            os.remove(file_path)
    except Exception as e:
        flash(f"Error deleting file from disk: {e}")
        # Proceed to delete from DB anyway? Usually yes, to keep DB clean.
    
    db.session.delete(file_record)
    db.session.commit()
    flash('File record deleted successfully.')
    
    # Redirect back to where they came from (patient details or file list)
    return redirect(request.referrer or url_for('doctor_dashboard'))

@app.route('/download/<filename>')
@login_required
def download_file(filename):
    # Authorization Check
    file_record = EncryptedFile.query.filter_by(filename=filename).first_or_404()
    
    # Allow if:
    # 1. User is the uploader (Doctor)
    # 2. User is the patient linked to the file
    
    is_authorized = False
    if current_user.role == 'doctor' and file_record.uploader_id == current_user.id:
        is_authorized = True
    elif current_user.role == 'patient':
        patient_record = Patient.query.get(file_record.patient_id)
        if patient_record and patient_record.patient_user_id == current_user.id:
            is_authorized = True
            
    if not is_authorized:
        abort(403) # Forbidden
        
    return render_template('download.html', filename=filename)

@app.route('/retrieve', methods=['POST'])
@login_required
def retrieve_file():
    filename = request.form.get('filename')
    secret_key = request.form.get('secret_key')
    
    # Re-check Auth
    file_record = EncryptedFile.query.filter_by(filename=filename).first_or_404()
    is_authorized = False
    if current_user.role == 'doctor' and file_record.uploader_id == current_user.id:
        is_authorized = True
    elif current_user.role == 'patient':
        patient_record = Patient.query.get(file_record.patient_id)
        if patient_record and patient_record.patient_user_id == current_user.id:
            is_authorized = True
            
    if not is_authorized:
        abort(403)

    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if not os.path.exists(file_path):
        flash('File not found')
        return redirect(url_for('index'))
        
    try:
        cipher = AESCipher(secret_key)
        with open(file_path, 'rb') as f:
            enc_data = f.read()
            
        dec_data = cipher.decrypt(enc_data)
        if dec_data is None:
             flash('Decryption failed. Invalid Key or File Corrupted.')
             return redirect(url_for('download_file', filename=filename))
             
        # Use original extension/name for the decrypted file
        original_ext = os.path.splitext(file_record.original_name)[1]
        # Or just use the original name prefixed?
        # Let's use "decrypted_" + original_name to preserve format
        dec_filename = f"decrypted_{file_record.original_name}"
        dec_path = os.path.join(app.config['UPLOAD_FOLDER'], dec_filename)
        
        with open(dec_path, 'wb') as f:
            f.write(dec_data)
            
        return send_file(dec_path, as_attachment=True, download_name=dec_filename)
        
    except Exception as e:
        flash(f"Decryption error: {str(e)}")
        return redirect(url_for('download_file', filename=filename))

# Public Verify Route (Optional authentication)
@app.route('/verify', methods=['GET', 'POST'])
def verify_watermark():
    if request.method == 'POST':
        if 'image' not in request.files:
            flash('No file part')
            return redirect(request.url)
        file = request.files['image']
        key = request.form.get('secret_key')
        
        if file:
            filename = secure_filename(file.filename)
            temp_path = os.path.join(app.config['UPLOAD_FOLDER'], f"verify_{filename}")
            file.save(temp_path)
            
            # Use lower ext to check
            ext = os.path.splitext(filename)[1].lower()
            is_image = ext in ['.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.webp']
            
            if not is_image:
                flash("Watermark verification is only supported for Image files. PDFs and Documents are not watermarked.")
                if os.path.exists(temp_path): os.remove(temp_path)
                return redirect(request.url)
                
            try:
                # Use Manager to extract
                wm_manager = WatermarkManager(key=key)
                msg = wm_manager.extract_invisible_watermark(temp_path)
                
                if msg:
                    flash(f"Watermark Found: {msg}")
                else:
                    flash("No invisible watermark detected or incorrect key.")
            except Exception as e:
                flash(f"Error: {e}")
            finally:
                if os.path.exists(temp_path): os.remove(temp_path)
            return redirect(request.url)
    return render_template('verify.html')

if __name__ == '__main__':
    app.run(debug=True, port=5001)
