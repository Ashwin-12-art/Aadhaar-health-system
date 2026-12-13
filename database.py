import mysql.connector
import os
from dotenv import load_dotenv
 
load_dotenv()
 
def get_connection():
    return mysql.connector.connect(
        host=os.getenv('DB_HOST'),
        user=os.getenv('DB_USER'),
        password=os.getenv('DB_PASSWORD'),
        database=os.getenv('DB_NAME')
    )
 
def init_db():
    conn = get_connection()
    cursor = conn.cursor()
 
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS patients (
            id INT AUTO_INCREMENT PRIMARY KEY,
            phone VARCHAR(15) UNIQUE NOT NULL,
            aadhaar VARCHAR(12) UNIQUE,
            name VARCHAR(100),
            age INT,
            blood_group VARCHAR(5),
            allergies TEXT,
            chronic_diseases TEXT,
            emergency_contact VARCHAR(15),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
 
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS doctors (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(100) UNIQUE NOT NULL,
            password VARCHAR(255) NOT NULL,
            name VARCHAR(100),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
 
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS admins (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(100) UNIQUE NOT NULL,
            password VARCHAR(255) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
 
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tests (
            id INT AUTO_INCREMENT PRIMARY KEY,
            patient_aadhaar VARCHAR(12) NOT NULL,
            test_name VARCHAR(200) NOT NULL,
            test_date DATE NOT NULL,
            hospital_name VARCHAR(200),
            notified BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_aadhaar) REFERENCES patients(aadhaar)
        )
    ''')
 
    conn.commit()
    cursor.close()
    conn.close()
    print("Database initialized successfully.")
 
 
# ---------- PATIENT QUERIES ----------
 
def get_patient_by_phone(phone):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM patients WHERE phone = %s", (phone,))
    patient = cursor.fetchone()
    cursor.close()
    conn.close()
    return patient
 
def get_patient_by_aadhaar(aadhaar):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM patients WHERE aadhaar = %s", (aadhaar,))
    patient = cursor.fetchone()
    cursor.close()
    conn.close()
    return patient
 
def create_patient(phone):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO patients (phone) VALUES (%s)", (phone,))
    conn.commit()
    cursor.close()
    conn.close()
 
def update_patient_profile(phone, data):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE patients
        SET aadhaar=%s, name=%s, age=%s, blood_group=%s,
            allergies=%s, chronic_diseases=%s, emergency_contact=%s
        WHERE phone=%s
    ''', (
        data['aadhaar'], data['name'], data['age'],
        data['blood_group'], data['allergies'],
        data['chronic_diseases'], data['emergency_contact'],
        phone
    ))
    conn.commit()
    cursor.close()
    conn.close()
 
 
# ---------- DOCTOR QUERIES ----------
 
def get_doctor_by_username(username):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM doctors WHERE username = %s", (username,))
    doctor = cursor.fetchone()
    cursor.close()
    conn.close()
    return doctor
 
def create_doctor(username, hashed_password, name):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO doctors (username, password, name) VALUES (%s, %s, %s)",
        (username, hashed_password, name)
    )
    conn.commit()
    cursor.close()
    conn.close()
 
 
# ---------- ADMIN QUERIES ----------
 
def get_admin_by_username(username):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM admins WHERE username = %s", (username,))
    admin = cursor.fetchone()
    cursor.close()
    conn.close()
    return admin
 
def create_admin(username, hashed_password):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO admins (username, password) VALUES (%s, %s)",
        (username, hashed_password)
    )
    conn.commit()
    cursor.close()
    conn.close()
 
def get_all_patients():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM patients ORDER BY created_at DESC")
    patients = cursor.fetchall()
    cursor.close()
    conn.close()
    return patients
 
 
# ---------- TEST QUERIES ----------
 
def schedule_test(patient_aadhaar, test_name, test_date, hospital_name):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO tests (patient_aadhaar, test_name, test_date, hospital_name)
        VALUES (%s, %s, %s, %s)
    ''', (patient_aadhaar, test_name, test_date, hospital_name))
    conn.commit()
    cursor.close()
    conn.close()
 
def get_tests_by_aadhaar(aadhaar):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT * FROM tests WHERE patient_aadhaar = %s ORDER BY test_date ASC",
        (aadhaar,)
    )
    tests = cursor.fetchall()
    cursor.close()
    conn.close()
    return tests
 
def get_upcoming_tests_for_reminder():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute('''
        SELECT t.*, p.name, p.phone, p.emergency_contact
        FROM tests t
        JOIN patients p ON t.patient_aadhaar = p.aadhaar
        WHERE t.test_date = DATE_ADD(CURDATE(), INTERVAL 3 DAY)
        AND t.notified = FALSE
    ''')
    tests = cursor.fetchall()
    cursor.close()
    conn.close()
    return tests
 
def mark_test_notified(test_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE tests SET notified = TRUE WHERE id = %s", (test_id,))
    conn.commit()
    cursor.close()
    conn.close()
 
