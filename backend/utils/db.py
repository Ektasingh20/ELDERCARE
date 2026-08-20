"""
Database Utility — SQLite (easily swappable with PostgreSQL/MySQL)
"""
import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'eldercare.db')

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row   # dict-like rows
    return conn

def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_conn()
    cur = conn.cursor()

    # ── Patients ─────────────────────────────────────────────────────────
    cur.execute("""
    CREATE TABLE IF NOT EXISTS patients (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        name        TEXT    NOT NULL,
        age         INTEGER,
        room        TEXT,
        caregiver   TEXT,
        caregiver_phone TEXT,
        doctor      TEXT,
        doctor_phone    TEXT,
        created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
    )""")

    # ── Sensor Readings ──────────────────────────────────────────────────
    cur.execute("""
    CREATE TABLE IF NOT EXISTS sensor_readings (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id    INTEGER,
        sensor_type   TEXT,    -- 'motion','door','bed','kitchen','bathroom'
        value         REAL,
        unit          TEXT,
        timestamp     DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(patient_id) REFERENCES patients(id)
    )""")

    # ── Vitals (Wearable) ────────────────────────────────────────────────
    cur.execute("""
    CREATE TABLE IF NOT EXISTS vitals (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id    INTEGER,
        heart_rate    REAL,
        spo2          REAL,
        body_temp     REAL,
        steps         INTEGER,
        timestamp     DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(patient_id) REFERENCES patients(id)
    )""")

    # ── Sleep Records ────────────────────────────────────────────────────
    cur.execute("""
    CREATE TABLE IF NOT EXISTS sleep_records (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id    INTEGER,
        sleep_start   DATETIME,
        sleep_end     DATETIME,
        total_hours   REAL,
        deep_pct      REAL,
        light_pct     REAL,
        rem_pct       REAL,
        awake_events  INTEGER,
        timestamp     DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(patient_id) REFERENCES patients(id)
    )""")

    # ── Medications ──────────────────────────────────────────────────────
    cur.execute("""
    CREATE TABLE IF NOT EXISTS medications (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id    INTEGER,
        name          TEXT,
        dose          TEXT,
        scheduled_time TEXT,   -- 'morning' | 'afternoon' | 'evening'
        taken         INTEGER DEFAULT 0,   -- 0=pending, 1=taken, -1=missed
        date          DATE,
        timestamp     DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(patient_id) REFERENCES patients(id)
    )""")

    # ── Alerts ───────────────────────────────────────────────────────────
    cur.execute("""
    CREATE TABLE IF NOT EXISTS alerts (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id    INTEGER,
        alert_type    TEXT,    -- 'no_movement','fall_risk','medication','sleep','routine'
        severity      TEXT,    -- 'critical','warning','info'
        message       TEXT,
        ml_confidence REAL,
        resolved      INTEGER DEFAULT 0,
        timestamp     DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(patient_id) REFERENCES patients(id)
    )""")

    # ── ML Anomaly Scores ────────────────────────────────────────────────
    cur.execute("""
    CREATE TABLE IF NOT EXISTS anomaly_scores (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id    INTEGER,
        score         REAL,
        features      TEXT,    -- JSON string of feature values
        model_used    TEXT,
        timestamp     DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(patient_id) REFERENCES patients(id)
    )""")

    conn.commit()
    conn.close()
    print("[DB] Database initialized successfully.")

    # Seed demo data if empty
    _seed_demo_data()

def _seed_demo_data():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM patients")
    if cur.fetchone()[0] > 0:
        conn.close()
        return

    print("[DB] Seeding demo data...")

    patients = [
        ("Ramesh Kumar",  74, "101", "Raj Kumar",   "+91-9876543210", "Dr. Sharma", "+91-9810011234"),
        ("Savita Devi",   68, "102", "Priya Singh",  "+91-9811122334", "Dr. Mehta",  "+91-9820033445"),
        ("Mohan Lal",     81, "103", "Anil Sharma",  "+91-9833344556", "Dr. Gupta",  "+91-9840055667"),
    ]
    cur.executemany(
        "INSERT INTO patients(name,age,room,caregiver,caregiver_phone,doctor,doctor_phone) VALUES(?,?,?,?,?,?,?)",
        patients
    )

    meds = [
        (1,"Metformin 500mg",   "500mg","morning",   1),
        (1,"Lisinopril 10mg",   "10mg", "afternoon", 1),
        (1,"Atorvastatin 20mg", "20mg", "evening",   0),
        (2,"Amlodipine 5mg",    "5mg",  "morning",   1),
        (2,"Aspirin 75mg",      "75mg", "afternoon", 1),
        (2,"Vitamin D3",        "60K",  "evening",   1),
        (3,"Warfarin 5mg",      "5mg",  "morning",   1),
        (3,"Digoxin 0.25mg",    "0.25mg","afternoon",0),
        (3,"Furosemide 40mg",   "40mg", "evening",   0),
    ]
    cur.executemany(
        "INSERT INTO medications(patient_id,name,dose,scheduled_time,taken,date) VALUES(?,?,?,?,?,date('now'))",
        meds
    )

    conn.commit()
    conn.close()
    print("[DB] Demo data seeded.")
