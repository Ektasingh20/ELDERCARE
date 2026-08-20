# backend/routes/alert_routes.py
from flask import Blueprint, jsonify, request
from utils.database import get_db
from utils.alert_service import send_alert

alert_bp = Blueprint('alerts', __name__)

@alert_bp.route('/', methods=['GET'])
def get_alerts():
    db = get_db()
    patient_id = request.args.get('patient_id')
    resolved   = request.args.get('resolved', '0')
    if patient_id:
        alerts = db.execute(
            "SELECT a.*, p.name as patient_name FROM alerts a JOIN patients p ON a.patient_id=p.id WHERE a.patient_id=? AND a.resolved=? ORDER BY a.created_at DESC",
            (patient_id, resolved)
        ).fetchall()
    else:
        alerts = db.execute(
            "SELECT a.*, p.name as patient_name FROM alerts a JOIN patients p ON a.patient_id=p.id WHERE a.resolved=? ORDER BY a.created_at DESC LIMIT 50",
            (resolved,)
        ).fetchall()
    db.close()
    return jsonify([dict(a) for a in alerts])

@alert_bp.route('/<int:aid>/resolve', methods=['PUT'])
def resolve_alert(aid):
    db = get_db()
    db.execute("UPDATE alerts SET resolved=1 WHERE id=?", (aid,))
    db.commit()
    db.close()
    return jsonify({'status': 'resolved'})

@alert_bp.route('/trigger', methods=['POST'])
def trigger_alert():
    data = request.json
    send_alert(
        patient_id    = data['patient_id'],
        alert_type    = data['alert_type'],
        severity      = data['severity'],
        message       = data['message'],
        anomaly_score = data.get('anomaly_score', 0.0),
    )
    return jsonify({'status': 'alert sent'})
