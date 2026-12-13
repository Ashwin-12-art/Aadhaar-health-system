"""One-time script to seed admins and doctors with bcrypt-hashed passwords."""
import os
from dotenv import load_dotenv
from flask import Flask
from flask_bcrypt import Bcrypt
import mysql.connector

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'temp')
bcrypt = Bcrypt(app)

conn = mysql.connector.connect(
    host=os.getenv('DB_HOST', 'localhost'),
    user=os.getenv('DB_USER', 'root'),
    password=os.getenv('DB_PASSWORD', ''),
    database=os.getenv('DB_NAME', 'aadhaar_health')
)
cursor = conn.cursor()

# ── Admins ──
admins = [
    ('admin1', 'admin2'),
    ('admin2', 'admin123'),
]

for username, password in admins:
    hashed = bcrypt.generate_password_hash(password).decode('utf-8')
    cursor.execute(
        "INSERT INTO admins (username, password) VALUES (%s, %s) "
        "ON DUPLICATE KEY UPDATE password = %s",
        (username, hashed, hashed)
    )
    print(f"[OK] Admin '{username}' inserted/updated")

# ── Doctors ──
doctors = [
    ('Ashwin@12',   'Ashwin-12',   'Dr. Ashwin'),
    ('Sharanya@07', 'Sharanya-07', 'Dr. Sharanya'),
]

for username, password, name in doctors:
    hashed = bcrypt.generate_password_hash(password).decode('utf-8')
    cursor.execute(
        "INSERT INTO doctors (username, password, name) VALUES (%s, %s, %s) "
        "ON DUPLICATE KEY UPDATE password = %s, name = %s",
        (username, hashed, name, hashed, name)
    )
    print(f"[OK] Doctor '{username}' ({name}) inserted/updated")

conn.commit()
cursor.close()
conn.close()
print("\nAll users seeded successfully!")
