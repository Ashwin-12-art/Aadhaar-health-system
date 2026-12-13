# Aadhaar Health System

A Flask and MySQL web application for managing Aadhaar-linked patient health profiles, medical test schedules, and automated test reminders across **Patient**, **Doctor**, and **Admin** portals.

## Features

- **Patient Portal (`/patient/login`, `/patient/dashboard`)**
  - Sign in or register using a 10-digit Indian mobile number (starting with `6`–`9`).
  - Update personal health profile: 12-digit Aadhaar number, name, age, blood group, allergies, chronic diseases, and emergency contact.
  - View scheduled medical tests linked to your Aadhaar number.
- **Doctor Portal (`/doctor/login`, `/doctor/dashboard`)**
  - Secure login with bcrypt-hashed passwords.
  - Look up patient profiles and test history by 12-digit Aadhaar number (`/doctor/search_patient` and `/get_patient_by_aadhaar`).
  - Schedule medical tests with test name, date, and hospital name (`/doctor/schedule_test`).
- **Admin Portal (`/admin/login`, `/admin/dashboard`)**
  - Secure login with bcrypt-hashed passwords.
  - View all registered patients and create or update Aadhaar-linked patient profiles (`/admin/update_patient`).
- **Automated Test Reminders**
  - Background `APScheduler` job checks every minute for tests scheduled 3 days from the current date (`notified = FALSE`), prints reminder details to the console, and marks them as notified.
- **Security**
  - CSRF protection via `Flask-WTF`, session management via `Flask-Login`, and password hashing via `Flask-Bcrypt`.

## Tech Stack

- **Backend:** Python, Flask, Flask-Login, Flask-Bcrypt, Flask-WTF, APScheduler, python-dotenv
- **Database:** MySQL (`mysql-connector-python`)
- **Frontend:** Jinja2 HTML templates (`templates/`), CSS (`static/`)

## Project Structure

```text
Aadhaar-health-system/
├── app.py               # Flask routes, auth, validation, and reminder scheduler
├── database.py          # MySQL connection, schema initialization, and queries
├── seed_users.py        # Optional script to seed sample admin and doctor accounts
├── requirements.txt     # Python dependencies
├── run.bat              # Windows batch script to start the Flask server
├── .env.example         # Example environment configuration
├── templates/           # HTML templates for portals and dashboards
└── static/              # Stylesheets and static assets
```

## Setup & Running Locally

1. **Create the MySQL database**
   ```sql
   CREATE DATABASE aadhaar_health;
   ```

2. **Configure environment variables**
   Copy `.env.example` to `.env` and update the values with your local settings:
   ```ini
   SECRET_KEY=your-secret-key-here
   FLASK_DEBUG=True

   DB_HOST=localhost
   DB_USER=root
   DB_PASSWORD=your-mysql-password
   DB_NAME=aadhaar_health
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Initialize tables and accounts**
   - Running `app.py` automatically calls `database.init_db()` to create the `patients`, `doctors`, `admins`, and `tests` tables.
   - To create doctor/admin accounts, either visit `/setup` in the browser *(recommended to disable in production)* or run:
     ```bash
     python seed_users.py
     ```

5. **Start the application**
   ```bash
   python app.py
   ```
   *(On Windows, you can also run `run.bat`.)*

   Open **http://127.0.0.1:5000** in your browser.
