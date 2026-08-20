# backend/routes/activity_routes.py
from flask import Blueprint, jsonify, request
from utils.database import get_db
from datetime import datetime, date

activity_bp = Blueprint('activity', __name__)

@activity_bp.route('/<int:pid>', methods=['GET'])
def get_activity(pid):
    db = get_db()
    days = int(request.args.get('days', 1))
    logs = db.execute(
        """SELECT * FROM activity_logs
           WHERE patient_id=?
           AND timestamp >= datetime('now', ?)
           ORDER BY timestamp DESC""",
        (pid, f'-{days} days')
    ).fetchall()
    db.close()
    return jsonify([dict(l) for l in logs])

@activity_bp.route('/<int:pid>/log', methods=['POST'])
def log_activity(pid):
    data = request.json
    db = get_db()
    db.execute(
        "INSERT INTO activity_logs(patient_id,timestamp,event_type,duration_minutes,location,is_anomaly,anomaly_score,notes) VALUES (?,?,?,?,?,?,?,?)",
        (pid, datetime.now().isoformat(), data.get('event_type'), data.get('duration_minutes'),
         data.get('location'), data.get('is_anomaly', 0), data.get('anomaly_score', 0.0), data.get('notes',''))
    )
    db.commit()
    db.close()
    return jsonify({'status': 'logged'})

@activity_bp.route('/<int:pid>/summary', methods=['GET'])
def daily_summary(pid):
    today = date.today().isoformat()
    db = get_db()
    logs = db.execute(
        "SELECT * FROM activity_logs WHERE patient_id=? AND timestamp LIKE ?",
        (pid, f'{today}%')
    ).fetchall()
    total_active = sum(l['duration_minutes'] for l in logs if l['event_type'] not in ('sleep','rest'))
    anomalies    = [dict(l) for l in logs if l['is_anomaly']]
    db.close()
    return jsonify({
        'date': today,
        'total_active_minutes': total_active,
        'event_count': len(logs),
        'anomalies': anomalies,
        'anomaly_count': len(anomalies),
    })
