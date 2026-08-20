# backend/utils/alert_service.py
"""
Alert notification service.
In production, configure Twilio SMS and email SMTP.
"""
import os
from datetime import datetime
from utils.database import get_db

# For real SMS: pip install twilio
# from twilio.rest import Client
# TWILIO_SID = os.getenv('TWILIO_SID')
# TWILIO_AUTH = os.getenv('TWILIO_AUTH')
# TWILIO_FROM = os.getenv('TWILIO_PHONE')

def send_alert(patient_id: int, alert_type: str, severity: str, message: str, anomaly_score: float):
    """Save alert to DB and send notifications."""
    db = get_db()
    c = db.cursor()

    # Save to database
    c.execute("""
        INSERT INTO alerts(patient_id, alert_type, severity, message, anomaly_score, notified)
        VALUES (?, ?, ?, ?, ?, 1)
    """, (patient_id, alert_type, severity, message, anomaly_score))
    db.commit()

    # Get caregiver contact
    patient = c.execute("SELECT * FROM patients WHERE id=?", (patient_id,)).fetchone()
    db.close()

    if patient:
        _send_sms(patient['caregiver_phone'], patient['name'], message, severity)
        _log_notification(patient['name'], patient['caregiver_name'], message)

def _send_sms(phone: str, patient_name: str, message: str, severity: str):
    """Send SMS via Twilio (configure credentials in .env)."""
    sms_body = f"🚨 ElderCare AI Alert [{severity.upper()}]\nPatient: {patient_name}\n{message}\nTime: {datetime.now().strftime('%H:%M')}"
    print(f"[SMS] To {phone}: {sms_body}")
    # Uncomment for real Twilio:
    # client = Client(TWILIO_SID, TWILIO_AUTH)
    # client.messages.create(body=sms_body, from_=TWILIO_FROM, to=phone)

def _log_notification(patient: str, caregiver: str, message: str):
    print(f"[ALERT] {datetime.now()} | Patient: {patient} | Caregiver: {caregiver} | {message}")
