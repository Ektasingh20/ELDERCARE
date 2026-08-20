"""API Routes — ML Analysis"""
from flask import Blueprint, request, jsonify
from models.ml_engine import run_full_analysis, get_anomaly_detector, get_risk_scorer
from utils.db import get_conn
import json

ml_bp = Blueprint('ml', __name__)

@ml_bp.route('/analyze', methods=['POST'])
def analyze():
    """Run full ML analysis on provided sensor data."""
    data = request.get_json()
    result = run_full_analysis(data)

    # Save score to DB
    conn = get_conn()
    conn.execute("""
        INSERT INTO anomaly_scores(patient_id, score, features, model_used)
        VALUES(?,?,?,?)
    """, (
        data.get('patient_id', 0),
        result['anomaly_detection']['anomaly_score'],
        json.dumps(data),
        'ensemble'
    ))
    conn.commit()
    conn.close()
    return jsonify(result)

@ml_bp.route('/history/<int:patient_id>', methods=['GET'])
def score_history(patient_id):
    """Get anomaly score history for a patient."""
    conn = get_conn()
    rows = conn.execute("""
        SELECT score, model_used, timestamp FROM anomaly_scores
        WHERE patient_id=? ORDER BY timestamp DESC LIMIT 48
    """, (patient_id,)).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@ml_bp.route('/feature-importance', methods=['GET'])
def feature_importance():
    scorer = get_risk_scorer()
    names  = ['inactivity','steps','sleep','wake_events','med_adherence',
              'heart_rate','spo2','routine_dev','bathroom','kitchen','hrv','hour']
    imp    = scorer.model.feature_importances_.tolist()
    return jsonify(dict(zip(names, imp)))

@ml_bp.route('/retrain/<int:patient_id>', methods=['POST'])
def retrain(patient_id):
    """Retrain anomaly detector with patient's real data."""
    conn   = get_conn()
    rows   = conn.execute("""
        SELECT features FROM anomaly_scores WHERE patient_id=?
        ORDER BY timestamp DESC LIMIT 200
    """, (patient_id,)).fetchall()
    conn.close()
    readings = [json.loads(r['features']) for r in rows]
    result = get_anomaly_detector().retrain_with_patient_data(readings)
    return jsonify(result)
