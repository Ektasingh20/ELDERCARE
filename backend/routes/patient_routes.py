# backend/routes/patient_routes.py
from flask import Blueprint, jsonify, request
from utils.database import get_db
from models.ml_engine import predictor
import json

patient_bp = Blueprint('patients', __name__)

@patient_bp.route('/add', methods=['POST'])
def add_patient():
    data = request.json
    db = get_db()
    c = db.cursor()
    c.execute("SELECT MAX(id) FROM patients")
    max_id = c.fetchone()[0] or 0
    new_id = max_id + 1
    c.execute(
        "INSERT INTO patients VALUES (?,?,?,?,?,?,?,CURRENT_TIMESTAMP)",
        (new_id, data['name'], data.get('age'), data.get('room'),
         data.get('caregiver_name',''), data.get('caregiver_phone',''), data.get('conditions',''))
    )
    db.commit()
    db.close()
    return jsonify({'status': 'added', 'id': new_id, 'name': data['name']})


    db = get_db()
    patients = db.execute("SELECT * FROM patients").fetchall()
    db.close()
    return jsonify([dict(p) for p in patients])

@patient_bp.route('/<int:pid>', methods=['GET'])
def get_patient(pid):
    db = get_db()
    patient = db.execute("SELECT * FROM patients WHERE id=?", (pid,)).fetchone()
    if not patient:
        return jsonify({'error': 'Not found'}), 404

    # Latest vitals
    vitals = db.execute(
        "SELECT * FROM vitals WHERE patient_id=? ORDER BY timestamp DESC LIMIT 1", (pid,)
    ).fetchone()

    # Today's medications
    from datetime import date
    today = date.today().isoformat()
    meds = db.execute(
        "SELECT * FROM medications WHERE patient_id=? AND date=?", (pid, today)
    ).fetchall()

    # Latest activity
    activities = db.execute(
        "SELECT * FROM activity_logs WHERE patient_id=? ORDER BY timestamp DESC LIMIT 20", (pid,)
    ).fetchall()

    # Active alerts
    alerts = db.execute(
        "SELECT * FROM alerts WHERE patient_id=? AND resolved=0 ORDER BY created_at DESC", (pid,)
    ).fetchall()

    db.close()
    return jsonify({
        'patient':    dict(patient),
        'vitals':     dict(vitals) if vitals else {},
        'medications':[dict(m) for m in meds],
        'activities': [dict(a) for a in activities],
        'alerts':     [dict(a) for a in alerts],
    })

@patient_bp.route('/<int:pid>/analyze', methods=['POST'])
def analyze_patient(pid):
    """Run ML analysis on latest sensor data for a patient."""
    sensor_data = request.json or {}
    baseline = {
        'avg_inactivity_at_hour': {'9': 15, '10': 15, '11': 20},
        'sleep_wake_count': 2,
        'med_adherence': 0.9,
        'routine_deviation': 10,
    }
    result = predictor.analyze(pid, sensor_data, baseline)
    return jsonify(result)

@patient_bp.route('/<int:pid>/vitals', methods=['POST'])
def save_vitals(pid):
    data = request.json
    db = get_db()
    db.execute(
        "INSERT INTO vitals(patient_id,timestamp,heart_rate,spo2,temperature,steps) VALUES (?,datetime('now'),?,?,?,?)",
        (pid, data.get('heart_rate'), data.get('spo2'), data.get('temperature'), data.get('steps'))
    )
    db.commit()
    db.close()
    return jsonify({'status': 'saved'})
