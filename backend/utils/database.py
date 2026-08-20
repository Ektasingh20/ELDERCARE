# backend/utils/database.py
import sqlite3
import os
import json
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'eldercare.db')

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()

    c.executescript("""
    CREATE TABLE IF NOT EXISTS patients (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        age INTEGER,
        room TEXT,
        caregiver_name TEXT,
        caregiver_phone TEXT,
        conditions TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS activity_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER,
        timestamp TEXT,
        event_type TEXT,
        duration_minutes REAL,
        location TEXT,
        is_anomaly INTEGER DEFAULT 0,
        anomaly_score REAL DEFAULT 0.0,
        notes TEXT,
        FOREIGN KEY(patient_id) REFERENCES patients(id)
    );

    CREATE TABLE IF NOT EXISTS vitals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER,
        timestamp TEXT,
        heart_rate INTEGER,
        spo2 REAL,
        temperature REAL,
        steps INTEGER,
        FOREIGN KEY(patient_id) REFERENCES patients(id)
    );

    CREATE TABLE IF NOT EXISTS medications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER,
        name TEXT,
        dosage TEXT,
        scheduled_time TEXT,
        taken INTEGER DEFAULT 0,
        taken_at TEXT,
        date TEXT,
        FOREIGN KEY(patient_id) REFERENCES patients(id)
    );

    CREATE TABLE IF NOT EXISTS alerts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER,
        alert_type TEXT,
        severity TEXT,
        message TEXT,
        anomaly_score REAL,
        notified INTEGER DEFAULT 0,
        resolved INTEGER DEFAULT 0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(patient_id) REFERENCES patients(id)
    );

    CREATE TABLE IF NOT EXISTS ml_patterns (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER,
        hour_of_day INTEGER,
        avg_movement REAL,
        avg_steps REAL,
        expected_location TEXT,
        day_of_week INTEGER,
        FOREIGN KEY(patient_id) REFERENCES patients(id)
    );
    """)

    # Seed patients if empty
    c.execute("SELECT COUNT(*) FROM patients")
    if c.fetchone()[0] == 0:
        patients = [
            (1, 'Ramesh Kumar',  74, 'Room 101', 'Raj Kumar',   '+91-9876543210', 'Diabetes, Hypertension'),
            (2, 'Savita Devi',   68, 'Room 102', 'Priya Sharma','+91-9812345678', 'Arthritis'),
            (3, 'Mohan Lal',     81, 'Room 103', 'Deepak Lal',  '+91-9800123456', 'Heart Disease, Dementia'),
        ]
        c.executemany("INSERT INTO patients VALUES (?,?,?,?,?,?,?,CURRENT_TIMESTAMP)", patients)

        # Seed medications
        today = datetime.now().strftime('%Y-%m-%d')
        meds = [
            (1,'Metformin 500mg', '500mg','08:00',1, '08:05', today),
            (1,'Lisinopril 10mg',  '10mg', '14:00',1, '14:03', today),
            (1,'Atorvastatin 20mg','20mg', '20:00',0, None,    today),
            (2,'Amlodipine 5mg',   '5mg',  '09:00',1, '09:10', today),
            (2,'Methotrexate',     '7.5mg','09:00',1, '09:10', today),
            (3,'Aspirin 75mg',     '75mg', '08:00',1, '08:02', today),
            (3,'Donepezil 10mg',   '10mg', '21:00',0, None,    today),
        ]
        c.executemany(
            "INSERT INTO medications(patient_id,name,dosage,scheduled_time,taken,taken_at,date) VALUES (?,?,?,?,?,?,?)",
            meds
        )

        # Seed activity logs
        import random
        now = datetime.now()
        for pid in [1,2,3]:
            base_events = [
                ('wake_up',       1,  'bedroom'),
                ('bathroom',      8,  'bathroom'),
                ('kitchen',       25, 'kitchen'),
                ('medication',    2,  'kitchen'),
                ('living_room',   60, 'living_room'),
                ('walk',          30, 'outdoor'),
                ('lunch',         20, 'kitchen'),
                ('rest',          45, 'bedroom'),
                ('tv_time',       90, 'living_room'),
                ('dinner',        25, 'kitchen'),
                ('medication',    2,  'kitchen'),
                ('sleep',        420, 'bedroom'),
            ]
            for i, (etype, dur, loc) in enumerate(base_events):
                anom = 0; score = round(random.uniform(0.05, 0.2), 2)
                if pid == 1 and etype == 'rest':
                    dur = 222; anom = 1; score = 0.942
                ts = now.replace(hour=min(6+i*1, 22), minute=random.randint(0,59),
                                  second=0, microsecond=0).isoformat()
                c.execute(
                    "INSERT INTO activity_logs(patient_id,timestamp,event_type,duration_minutes,location,is_anomaly,anomaly_score) VALUES (?,?,?,?,?,?,?)",
                    (pid, ts, etype, dur, loc, anom, score)
                )

        # Seed alerts
        alerts_data = [
            (1,'inactivity','critical','No movement for 3h 42min (threshold: 90min)',0.942,0,0),
            (1,'sleep','warning','4 wake events detected (threshold: 2)',0.62,1,0),
            (3,'medication','warning','Evening dose Donepezil not taken',0.45,1,0),
        ]
        c.executemany(
            "INSERT INTO alerts(patient_id,alert_type,severity,message,anomaly_score,notified,resolved) VALUES (?,?,?,?,?,?,?)",
            alerts_data
        )

    conn.commit()
    conn.close()
    print("✅ Database initialized")
