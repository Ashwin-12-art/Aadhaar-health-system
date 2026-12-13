from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, Blueprint
from flask_bcrypt import Bcrypt
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_wtf.csrf import CSRFProtect
from apscheduler.schedulers.background import BackgroundScheduler
from dotenv import load_dotenv
import os

import database as db

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'fallback_secret_key')

bcrypt = Bcrypt(app)
csrf = CSRFProtect(app)
login_manager = LoginManager(app)
login_manager.login_view = 'index'

# Blueprints (removed for simplicity, using direct routes)


def validate_aadhaar(aadhaar: str) -> bool:
    """Validate Aadhaar: must be exactly 12 digits."""
    return bool(aadhaar and aadhaar.isdigit() and len(aadhaar) == 12)


def validate_phone(phone: str) -> bool:
    """Validate Indian phone: must be exactly 10 digits starting with 6-9."""
    if not phone or not phone.isdigit() or len(phone) != 10:
        return False
    return phone[0] in ('6', '7', '8', '9')


# ─────────────────────────────────────────
# USER CLASS FOR FLASK-LOGIN
# ─────────────────────────────────────────

class User(UserMixin):
    def __init__(self, id, role):
        self.id = str(id)
        self.role = role


@login_manager.user_loader
def load_user(user_id):
    role = session.get('role')
    if role == 'patient':
        patient = db.get_patient_by_phone(session.get('phone'))
        if patient:
            return User(patient['id'], 'patient')
    elif role == 'doctor':
        doctor = db.get_doctor_by_username(session.get('username'))
        if doctor:
            return User(doctor['id'], 'doctor')
    elif role == 'admin':
        admin = db.get_admin_by_username(session.get('username'))
        if admin:
            return User(admin['id'], 'admin')
    return None


# ─────────────────────────────────────────
# REMINDER SCHEDULER
# ─────────────────────────────────────────

def send_reminders():
    tests = db.get_upcoming_tests_for_reminder()
    for test in tests:
        print("─" * 50)
        print(f"[SMS REMINDER]")
        print(f"  To      : {test['phone']} ({test['name']})")
        print(f"  Message : Reminder! Your test '{test['test_name']}'")
        print(f"            is scheduled on {test['test_date']}")
        print(f"            at {test['hospital_name']}.")
        print(f"  Emergency Contact: {test['emergency_contact']}")
        print("─" * 50)
        db.mark_test_notified(test['id'])

scheduler = BackgroundScheduler()
scheduler.add_job(send_reminders, 'interval', minutes=1)
scheduler.start()


# ─────────────────────────────────────────
# LANDING PAGE
# ─────────────────────────────────────────

@app.route('/')
def index():
    return render_template('index.html')


# ─────────────────────────────────────────
# PATIENT ROUTES
# ─────────────────────────────────────────

@app.route('/patient/login', methods=['GET', 'POST'])
def patient_login():
    if request.method == 'POST':
        phone = request.form.get('phone', '').strip()

        if not validate_phone(phone):
            flash('Enter a valid 10-digit Indian mobile number starting with 6-9.', 'danger')
            return render_template('patient_login.html')

        patient = db.get_patient_by_phone(phone)
        if not patient:
            db.create_patient(phone)
            patient = db.get_patient_by_phone(phone)
            flash('Welcome! New account created. Please update your profile.', 'info')

        session['role'] = 'patient'
        session['phone'] = phone
        login_user(User(patient['id'], 'patient'))
        return redirect(url_for('patient_dashboard'))

    return render_template('patient_login.html')


@app.route('/patient/dashboard', methods=['GET', 'POST'])
@login_required
def patient_dashboard():
    if session.get('role') != 'patient':
        return redirect(url_for('index'))
    
    patient = db.get_patient_by_phone(session['phone'])

    if request.method == 'POST':
        # --- Update Profile Logic ---
        aadhaar = request.form.get('aadhaar', '').strip()
        name    = request.form.get('name', '').strip()
        age     = request.form.get('age', '').strip()
        blood   = request.form.get('blood_group', '').strip()
        allerg  = request.form.get('allergies', '').strip()
        chronic = request.form.get('chronic_diseases', '').strip()
        emerg   = request.form.get('emergency_contact', '').strip()

        # Validation
        error = False
        if not validate_aadhaar(aadhaar):
            flash('Invalid Aadhaar number. Must be 12 digits.', 'danger')
            error = True
        elif not age.isdigit() or not (1 <= int(age) <= 120):
            flash('Enter a valid age between 1 and 120.', 'danger')
            error = True
        else:
            existing = db.get_patient_by_aadhaar(aadhaar)
            if existing and existing['phone'] != session['phone']:
                flash('This Aadhaar is already linked to another account.', 'danger')
                error = True

        if not error:
            db.update_patient_profile(session['phone'], {
                'aadhaar': aadhaar, 'name': name, 'age': int(age),
                'blood_group': blood, 'allergies': allerg,
                'chronic_diseases': chronic, 'emergency_contact': emerg
            })
            flash('Profile updated successfully!', 'success')
            return redirect(url_for('patient_dashboard'))

    # --- Render Dashboard Logic ---
    tests = []
    if patient and patient.get('aadhaar'):
        tests = db.get_tests_by_aadhaar(patient['aadhaar'])
    return render_template('patient_dashboard.html', patient=patient, tests=tests)


# ─────────────────────────────────────────
# DOCTOR ROUTES
# ─────────────────────────────────────────

@app.route('/doctor/login', methods=['GET', 'POST'])
def doctor_login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        doctor = db.get_doctor_by_username(username)
        if not doctor or not bcrypt.check_password_hash(doctor['password'], password):
            flash('Invalid username or password.', 'danger')
            return render_template('doctor_login.html')

        session['role'] = 'doctor'
        session['username'] = username
        login_user(User(doctor['id'], 'doctor'))
        return redirect(url_for('doctor_dashboard'))

    return render_template('doctor_login.html')


@app.route('/doctor/dashboard')
@login_required
def doctor_dashboard():
    if session.get('role') != 'doctor':
        return redirect(url_for('index'))
    doctor = db.get_doctor_by_username(session['username'])
    return render_template('doctor_dashboard.html', doctor=doctor)


@app.route('/doctor/search_patient', methods=['POST'])
@login_required
def search_patient():
    if session.get('role') != 'doctor':
        return redirect(url_for('index'))

    aadhaar = request.form.get('aadhaar', '').strip()

    if not validate_aadhaar(aadhaar):
        flash('Invalid Aadhaar number. Must be exactly 12 digits.', 'danger')
        return redirect(url_for('doctor_dashboard'))

    patient = db.get_patient_by_aadhaar(aadhaar)
    if not patient:
        flash('No patient found with that Aadhaar number.', 'warning')
        return redirect(url_for('doctor_dashboard'))

    tests = db.get_tests_by_aadhaar(aadhaar)
    return render_template('patient_details.html', patient=patient, tests=tests)


@app.route('/get_patient_by_aadhaar', methods=['POST'])
@login_required
def get_patient_json():
    """Support JSON lookup for doctor dashboard."""
    if session.get('role') != 'doctor':
        return jsonify({'error': 'Unauthorized'}), 401
    
    data = request.get_json()
    aadhaar = data.get('aadhaar')
    
    if not validate_aadhaar(aadhaar):
        return jsonify({'error': 'Invalid Aadhaar number. Must be 12 digits.'}), 400
        
    patient = db.get_patient_by_aadhaar(aadhaar)
    if not patient:
        return jsonify({'error': 'Patient not found'}), 404
        
    tests = db.get_tests_by_aadhaar(aadhaar)
    # Convert dates for JSON serialization
    for t in tests:
        if t.get('test_date'):
            t['test_date'] = t['test_date'].strftime('%Y-%m-%d') if hasattr(t['test_date'], 'strftime') else str(t['test_date'])
        # Add doctor_name if missing from DB join (simplified)
        t['doctor_name'] = "System" 
            
    return jsonify({
        'name': patient['name'],
        'age': patient['age'],
        'blood_group': patient['blood_group'],
        'emergency_contact': patient['emergency_contact'],
        'allergies': patient['allergies'],
        'chronic_diseases': patient['chronic_diseases'],
        'tests': tests
    })


@app.route('/doctor/schedule_test', methods=['POST'])
@login_required
def schedule_test():
    if session.get('role') != 'doctor':
        return redirect(url_for('index'))

    if request.is_json:
        data = request.get_json()
        aadhaar   = data.get('patient_aadhaar', '').strip()
        test_name = data.get('test_name', '').strip()
        test_date = data.get('test_date', '').strip()
        hospital  = data.get('hospital_name', '').strip()
    else:
        aadhaar   = request.form.get('aadhaar', '').strip()
        test_name = request.form.get('test_name', '').strip()
        test_date = request.form.get('test_date', '').strip()
        hospital  = request.form.get('hospital_name', '').strip()

    if not validate_aadhaar(aadhaar):
        if request.is_json:
            return jsonify({'error': 'Invalid Aadhaar number. Must be 12 digits.'}), 400
        flash('Invalid Aadhaar number. Must be 12 digits.', 'danger')
        return redirect(url_for('doctor_dashboard'))

    if not test_name or not test_date or not hospital:
        if request.is_json:
            return jsonify({'error': 'All fields are required'}), 400
        flash('All fields are required to schedule a test.', 'danger')
        return redirect(url_for('doctor_dashboard'))

    db.schedule_test(aadhaar, test_name, test_date, hospital)
    
    if request.is_json:
        return jsonify({'status': 'success'})
        
    flash(f'Test "{test_name}" scheduled successfully!', 'success')
    return redirect(url_for('doctor_dashboard'))


# ─────────────────────────────────────────
# ADMIN ROUTES
# ─────────────────────────────────────────

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        admin = db.get_admin_by_username(username)
        if not admin or not bcrypt.check_password_hash(admin['password'], password):
            flash('Invalid admin credentials.', 'danger')
            return render_template('admin_login.html')

        session['role'] = 'admin'
        session['username'] = username
        login_user(User(admin['id'], 'admin'))
        return redirect(url_for('admin_dashboard'))

    return render_template('admin_login.html')


@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    if session.get('role') != 'admin':
        return redirect(url_for('index'))
    patients = db.get_all_patients()
    return render_template('admin_dashboard.html', patients=patients)


@app.route('/admin/update_patient', methods=['POST'])
@login_required
def admin_update_patient():
    if session.get('role') != 'admin':
        return redirect(url_for('index'))

    phone   = request.form.get('phone', '').strip()
    aadhaar = request.form.get('aadhaar', '').strip()

    if not validate_phone(phone):
        flash('Invalid phone number. Must be 10 digits starting with 6-9.', 'danger')
        return redirect(url_for('admin_dashboard'))

    if not validate_aadhaar(aadhaar):
        flash('Invalid Aadhaar number. Must be exactly 12 digits.', 'danger')
        return redirect(url_for('admin_dashboard'))

    # Check for Aadhaar uniqueness
    existing_by_aadhaar = db.get_patient_by_aadhaar(aadhaar)
    if existing_by_aadhaar and existing_by_aadhaar['phone'] != phone:
        flash(f'Aadhaar {aadhaar} is already linked to phone: {existing_by_aadhaar["phone"]}.', 'danger')
        return redirect(url_for('admin_dashboard'))

    # Ensure patient exists
    patient = db.get_patient_by_phone(phone)
    if not patient:
        db.create_patient(phone)
        flash(f'New record initialized for {phone}.', 'info')

    try:
        db.update_patient_profile(phone, {
            'aadhaar':           aadhaar,
            'name':              request.form.get('name', '').strip(),
            'age':               request.form.get('age') if request.form.get('age') else 0,
            'blood_group':       request.form.get('blood_group', '').strip(),
            'allergies':         request.form.get('allergies', '').strip(),
            'chronic_diseases':  request.form.get('chronic_diseases', '').strip(),
            'emergency_contact': request.form.get('emergency_contact', '').strip()
        })
        flash('Patient record updated successfully.', 'success')
    except Exception as e:
        flash(f'Database Error: {str(e)}', 'danger')

    return redirect(url_for('admin_dashboard'))


# ─────────────────────────────────────────
# SETUP — create doctor / admin accounts
# ─────────────────────────────────────────

@app.route('/setup', methods=['GET', 'POST'])
def setup():
    """
    One-time route to create your first doctor and admin accounts.
    DISABLE this route after first use in production.
    """
    if request.method == 'POST':
        role     = request.form.get('role')
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        name     = request.form.get('name', '').strip()

        if not username or not password:
            flash('Username and password are required.', 'danger')
            return render_template('setup.html')

        hashed = bcrypt.generate_password_hash(password).decode('utf-8')

        try:
            if role == 'doctor':
                db.create_doctor(username, hashed, name)
                flash(f'Doctor "{username}" created successfully!', 'success')
            elif role == 'admin':
                db.create_admin(username, hashed)
                flash(f'Admin "{username}" created successfully!', 'success')
            else:
                flash('Select a valid role.', 'danger')
        except Exception as e:
            flash(f'Error: {str(e)}', 'danger')

        return redirect(url_for('setup'))

    return render_template('setup.html')


# ─────────────────────────────────────────
# LOGOUT
# ─────────────────────────────────────────

@app.route('/logout')
@login_required
def logout():
    logout_user()
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))


# ─────────────────────────────────────────
# RUN
# ─────────────────────────────────────────

if __name__ == '__main__':
    db.init_db()
    app.run(debug=True)
