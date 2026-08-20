"""API Routes — Sensor Data"""
from flask import Blueprint, request, jsonify
from utils.db import get_conn
from models.ml_engine import run_full_analysis
from utils.alert_service import process_ml_result
from utils.sensor_simulator import SensorSimulator
from datetime import datetime

sensor_bp = Blueprint('sensors', __name__)

@sensor_bp.route('/reading', methods=['POST'])
def receive_reading():
    """Receive sensor data → run ML → generate alerts if needed."""
    data = request.get_json()
    patient_id = data.get('patient_id', 1)

    # Save raw reading
    conn = get_conn()
    conn.execute("""
        INSERT INTO sensor_readings(patient_id, sensor_type, value, unit)
        VALUES(?,?,?,?)
    """, (patient_id, data.get('sensor_type','motion'),
          data.get('value', 0), data.get('unit','')))
    conn.commit()
    conn.close()

    # Run ML pipeline
    ml_result = run_full_analysis(data)

    # Create alerts if needed
    new_alerts = []
    if ml_result['should_alert']:
        new_alerts = process_ml_result(patient_id, ml_result, data)

    return jsonify({'ml_result': ml_result, 'alerts_created': len(new_alerts)})

@sensor_bp.route('/simulate/<int:patient_id>', methods=['GET'])
def simulate(patient_id):
    """Get a simulated sensor reading for testing."""
    mode = request.args.get('mode', 'normal')
    sim  = SensorSimulator(patient_id, anomaly_mode=(mode=='anomaly'))
    reading = sim.get_current_reading()
    ml_result = run_full_analysis(reading)
    return jsonify({'reading': reading, 'ml_analysis': ml_result})

@sensor_bp.route('/vitals', methods=['POST'])
def save_vitals():
    d = request.get_json()
    conn = get_conn()
    conn.execute("""
        INSERT INTO vitals(patient_id, heart_rate, spo2, body_temp, steps)
        VALUES(?,?,?,?,?)
    """, (d['patient_id'], d.get('heart_rate'), d.get('spo2'),
          d.get('body_temp'), d.get('steps', 0)))
    conn.commit()
    conn.close()
    return jsonify({'status': 'saved'})

@sensor_bp.route('/vitals/<int:patient_id>', methods=['GET'])
def get_vitals(patient_id):
    conn = get_conn()
    rows = conn.execute("""
        SELECT * FROM vitals WHERE patient_id=?
        ORDER BY timestamp DESC LIMIT 24
    """, (patient_id,)).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])
