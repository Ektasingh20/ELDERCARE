# backend/app.py
# ElderCare AI — Flask Backend
# Run: python app.py

from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_socketio import SocketIO, emit
import sqlite3, json, os, threading, time, random
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'eldercare-secret-2024'
CORS(app, origins=["http://localhost:3000"])
socketio = SocketIO(app, cors_allowed_origins="http://localhost:3000")

DB_PATH = os.path.join(os.path.dirname(__file__), 'eldercare.db')

# ── Database Setup ────────────────────────────────────────────────
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS patients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        age INTEGER,
        location TEXT,
        caregiver_name TEXT,
        caregiver_email TEXT,
        caregiver_phone TEXT,
        conditions TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS sensor_data (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER,
        heart_rate REAL,
        spo2 REAL,
        steps INTEGER,
        inactive_minutes INTEGER,
        current_location TEXT,
        risk_score REAL,
        status TEXT,
        timestamp TEXT DEFAULT CURRENT_TIMESTAMP
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS alerts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER,
        alert_type TEXT,
        message TEXT,
        severity TEXT,
        status TEXT DEFAULT 'active',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')

    # Demo patients agar empty hai
    c.execute("SELECT COUNT(*) FROM patients")
    if c.fetchone()[0] == 0:
        demo = [
            ('Ramesh Kumar', 74, '45, Shastri Nagar, Jaipur', 'Raj Kumar (Beta)', 'raj@gmail.com', '+91-9876543210', 'Diabetes, BP'),
            ('Savita Devi',  68, '12, Civil Lines, Ajmer',    'Priya Sharma (Beti)', 'priya@gmail.com', '+91-9876543211', 'Arthritis'),
            ('Mohan Lal',    81, '7, Subhash Nagar, Jodhpur', 'Deepak Lal (Beta)',  'deepak@gmail.com', '+91-9876543212', 'Heart, BP'),
        ]
        c.executemany("INSERT INTO patients (name,age,location,caregiver_name,caregiver_email,caregiver_phone,conditions) VALUES (?,?,?,?,?,?,?)", demo)
    conn.commit()
    conn.close()

# ── ML Predictor ──────────────────────────────────────────────────
def load_ml_models():
    try:
        import joblib
        model_dir = os.path.join(os.path.dirname(__file__), 'models', 'smote')
        rf     = joblib.load(os.path.join(model_dir, 'random_forest_smote.pkl'))
        scaler = joblib.load(os.path.join(model_dir, 'scaler.pkl'))
        feats  = joblib.load(os.path.join(model_dir, 'feature_names.pkl'))
        return rf, scaler, feats, True
    except:
        return None, None, None, False

RF_MODEL, SCALER, FEATURES, ML_LOADED = load_ml_models()

def predict_risk(patient_data):
    if not ML_LOADED:
        # Simple rule-based fallback
        score = 0
        if patient_data.get('heart_rate', 75) > 100: score += 30
        if patient_data.get('spo2', 97) < 95:        score += 30
        if patient_data.get('inactive_minutes', 0) > 120: score += 25
        if patient_data.get('steps', 100) < 10:      score += 15
        return min(score, 100)
    try:
        import numpy as np
        GENDER_MAP   = {'Male':0,'Female':1}
        MARITAL_MAP  = {'Married':0,'Single':1,'Widowed':2,'Divorced':3}
        SMOKING_MAP  = {'Never':0,'Former':1,'Current':2}
        ALCOHOL_MAP  = {'Never':0,'Occasionally':1,'Regularly':2}
        feat_vals = {
            'Age':                     float(patient_data.get('age', 70)),
            'Gender':                  float(GENDER_MAP.get(patient_data.get('gender','Male'),0)),
            'Education_Level':         float(patient_data.get('education_level', 2)),
            'Marital_Status':          float(MARITAL_MAP.get(patient_data.get('marital_status','Married'),0)),
            'Chronic_Diseases':        float(patient_data.get('chronic_diseases', 1)),
            'Glucose_Level':           float(patient_data.get('glucose_level', 100)),
            'BMI':                     float(patient_data.get('bmi', 25)),
            'MMSE_Score':              float(patient_data.get('mmse_score', 27)),
            'GDS_Score':               float(patient_data.get('gds_score', 5)),
            'Sleep_Quality_Score':     float(patient_data.get('sleep_quality_score', 7)),
            'Physical_Activity_Score': float(patient_data.get('physical_activity_score', 6)),
            'Smoking_Status':          float(SMOKING_MAP.get(patient_data.get('smoking_status','Never'),0)),
            'Alcohol_Use':             float(ALCOHOL_MAP.get(patient_data.get('alcohol_use','Never'),0)),
        }
        X = np.array([[feat_vals.get(f, 0) for f in FEATURES]])
        X_sc = SCALER.transform(X)
        prob = float(RF_MODEL.predict_proba(X_sc)[0][1])
        return round(prob * 100, 1)
    except:
        return 30.0

# ── Email Alert ───────────────────────────────────────────────────
def send_email_alert(to_email, patient_name, alert_msg, risk_score):
    try:
        import smtplib
        from email.mime.text import MIMEText
        from email.mime.multipart import MIMEMultipart

        config_path = os.path.join(os.path.dirname(__file__), 'email_config.json')
        if not os.path.exists(config_path):
            print(f"[EMAIL] Config not found — alert not sent for {patient_name}")
            return False

        with open(config_path) as f:
            cfg = json.load(f)

        if not cfg.get('enabled', False):
            print(f"[EMAIL] Email disabled in config")
            return False

        msg = MIMEMultipart('alternative')
        msg['Subject'] = f"⚠️ ElderCare Alert — {patient_name} needs attention!"
        msg['From']    = cfg['sender_email']
        msg['To']      = to_email

        html = f"""
        <html><body style="font-family:Arial;background:#0d1117;color:#c9d1d9;padding:20px">
        <div style="max-width:500px;margin:auto;background:#161b22;border-radius:12px;
                    border:1px solid #f85149;padding:24px">
            <h2 style="color:#f85149">⚠️ ElderCare Alert</h2>
            <p><b>Patient:</b> {patient_name}</p>
            <p><b>Alert:</b> {alert_msg}</p>
            <p><b>Risk Score:</b> <span style="color:#f85149;font-size:20px">{risk_score}/100</span></p>
            <p style="color:#8b949e;font-size:12px">
                Please check on {patient_name} immediately or call emergency services if needed.
            </p>
            <hr style="border-color:#30363d">
            <p style="color:#8b949e;font-size:11px">ElderCare AI — GEC Ajmer Semester 7 Project</p>
        </div>
        </body></html>
        """
        msg.attach(MIMEText(html, 'html'))

        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
            server.login(cfg['sender_email'], cfg['app_password'])
            server.sendmail(cfg['sender_email'], to_email, msg.as_string())

        print(f"[EMAIL] ✅ Alert sent to {to_email} for {patient_name}")
        return True

    except Exception as e:
        print(f"[EMAIL] ❌ Failed: {e}")
        return False

# ── Routes ────────────────────────────────────────────────────────
# Yeh code app.py mein add karo
# @app.route('/api/health') ke UPAR paste karo

from twilio_call import make_emergency_call

@app.route('/api/emergency-call', methods=['POST'])
def emergency_call():
    d          = request.json or {}
    to_number  = d.get('phone', '+918890117153')
    patient    = d.get('patient_name', 'Patient')
    risk       = d.get('risk_score', 0)
    result     = make_emergency_call(to_number, patient, risk)
    return jsonify(result)

@app.route('/api/status')
def status():
    return jsonify({'status': 'online', 'ml_loaded': ML_LOADED, 'version': '2.0'})

# Patients
@app.route('/api/patients', methods=['GET'])
def get_patients():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    patients = [dict(r) for r in conn.execute("SELECT * FROM patients ORDER BY id").fetchall()]
    conn.close()
    return jsonify(patients)

@app.route('/api/patients/add', methods=['POST'])
def add_patient():
    d = request.json
    conn = sqlite3.connect(DB_PATH)
    cur = conn.execute(
        "INSERT INTO patients (name,age,location,caregiver_name,caregiver_email,caregiver_phone,conditions) VALUES (?,?,?,?,?,?,?)",
        (d.get('name'), d.get('age'), d.get('location'), d.get('caregiver_name'),
         d.get('caregiver_email',''), d.get('caregiver_phone',''), d.get('conditions',''))
    )
    conn.commit()
    conn.row_factory = sqlite3.Row
    patient = dict(conn.execute("SELECT * FROM patients WHERE id=?", (cur.lastrowid,)).fetchone())
    conn.close()
    return jsonify(patient), 201

@app.route('/api/patients/<int:pid>', methods=['DELETE'])
def delete_patient(pid):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM patients WHERE id=?", (pid,))
    conn.commit()
    conn.close()
    return jsonify({'deleted': pid})

# Sensor data
@app.route('/api/sensor', methods=['POST'])
def receive_sensor():
    d = request.json
    patient_id = d.get('patient_id', 1)

    # Get patient info for ML
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    patient = conn.execute("SELECT * FROM patients WHERE id=?", (patient_id,)).fetchone()

    patient_ml = dict(patient) if patient else {}
    patient_ml.update(d)
    risk_score = predict_risk(patient_ml)

    # Determine status
    if risk_score >= 70:   status = 'HIGH RISK'
    elif risk_score >= 40: status = 'WARNING'
    else:                  status = 'NORMAL'

    # Save sensor data
    conn.execute(
        "INSERT INTO sensor_data (patient_id,heart_rate,spo2,steps,inactive_minutes,current_location,risk_score,status) VALUES (?,?,?,?,?,?,?,?)",
        (patient_id, d.get('heart_rate',75), d.get('spo2',97), d.get('steps',50),
         d.get('inactive_minutes',0), d.get('location','Living Room'), risk_score, status)
    )

    # Auto-alert if HIGH RISK
    if risk_score >= 70 and patient:
        msg = d.get('alert_message', f'Risk score is {risk_score}/100')
        conn.execute(
            "INSERT INTO alerts (patient_id,alert_type,message,severity) VALUES (?,?,?,?)",
            (patient_id, 'ML_ALERT', msg, 'HIGH')
        )
        caregiver_email = patient['caregiver_email']
        if caregiver_email:
            threading.Thread(
                target=send_email_alert,
                args=(caregiver_email, patient['name'], msg, risk_score),
                daemon=True
            ).start()

    conn.commit()
    conn.close()

    result = {'risk_score': risk_score, 'status': status, 'ml_loaded': ML_LOADED}
    socketio.emit('sensor_update', {**d, **result, 'patient_id': patient_id})
    return jsonify(result)

# Alerts
@app.route('/api/alerts', methods=['GET'])
def get_alerts():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    alerts = [dict(r) for r in conn.execute(
        "SELECT a.*, p.name as patient_name FROM alerts a LEFT JOIN patients p ON a.patient_id=p.id ORDER BY a.created_at DESC LIMIT 50"
    ).fetchall()]
    conn.close()
    return jsonify(alerts)

@app.route('/api/alerts/<int:aid>/acknowledge', methods=['POST'])
def ack_alert(aid):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("UPDATE alerts SET status='acknowledged' WHERE id=?", (aid,))
    conn.commit()
    conn.close()
    return jsonify({'status': 'acknowledged'})

@app.route('/api/alerts/<int:aid>/resolve', methods=['POST'])
def resolve_alert(aid):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("UPDATE alerts SET status='resolved' WHERE id=?", (aid,))
    conn.commit()
    conn.close()
    return jsonify({'status': 'resolved'})

# ML info
@app.route('/api/ml/info', methods=['GET'])
def ml_info():
    try:
        with open(os.path.join(os.path.dirname(__file__), 'models', 'smote', 'metrics.json')) as f:
            metrics = json.load(f)
    except:
        metrics = {}
    return jsonify({'ml_loaded': ML_LOADED, 'metrics': metrics})

# Activity log
@app.route('/api/activity/<int:patient_id>', methods=['GET'])
def get_activity(patient_id):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    data = [dict(r) for r in conn.execute(
        "SELECT * FROM sensor_data WHERE patient_id=? ORDER BY timestamp DESC LIMIT 100",
        (patient_id,)
    ).fetchall()]
    conn.close()
    return jsonify(data)

# Email config setup
@app.route('/api/email/setup', methods=['POST'])
def setup_email():
    d = request.json
    config = {
        'enabled':      True,
        'sender_email': d.get('sender_email',''),
        'app_password': d.get('app_password',''),
    }
    config_path = os.path.join(os.path.dirname(__file__), 'email_config.json')
    with open(config_path, 'w') as f:
        json.dump(config, f, indent=2)
    return jsonify({'status': 'saved'})

# ── SocketIO Events ───────────────────────────────────────────────
@socketio.on('connect')
def on_connect():
    emit('status', {'connected': True, 'ml_loaded': ML_LOADED})

@socketio.on('simulate')
def on_simulate(data):
    scenario = data.get('scenario', 'normal')
    patient_id = data.get('patient_id', 1)

    scenarios = {
        'normal':     {'heart_rate':74,  'spo2':97.4, 'steps':62,  'inactive_minutes':18,  'location':'Living Room', 'alert_message': None},
        'inactivity': {'heart_rate':70,  'spo2':96.8, 'steps':3,   'inactive_minutes':195, 'location':'Bedroom',     'alert_message': 'No movement for 3+ hours!'},
        'sleep':      {'heart_rate':82,  'spo2':95.5, 'steps':22,  'inactive_minutes':8,   'location':'Bedroom',     'alert_message': '5 wake events detected at night'},
        'medication': {'heart_rate':77,  'spo2':97.1, 'steps':38,  'inactive_minutes':35,  'location':'Living Room', 'alert_message': 'Medicine not taken — 45 min overdue'},
        'fall':       {'heart_rate':101, 'spo2':94.2, 'steps':14,  'inactive_minutes':2,   'location':'Bathroom',    'alert_message': 'Bathroom visits 4x normal — Fall risk HIGH'},
    }
    sim = scenarios.get(scenario, scenarios['normal'])
    sim['patient_id'] = patient_id

    risk = predict_risk(sim)
    status = 'HIGH RISK' if risk >= 70 else ('WARNING' if risk >= 40 else 'NORMAL')

    emit('sensor_update', {**sim, 'risk_score': risk, 'status': status})

# ── Start ─────────────────────────────────────────────────────────
if __name__ == '__main__':
    init_db()
    print("\n" + "="*50)
    print("  ElderCare AI Backend — Starting...")
    print(f"  ML Models: {'✅ Loaded' if ML_LOADED else '⚠️ Fallback mode'}")
    print("  URL: http://localhost:5000")
    print("="*50 + "\n")
    socketio.run(app, debug=True, port=5000)
