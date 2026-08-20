# backend/twilio_call.py
import os
from twilio.rest import Client

TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_NUMBER = os.getenv("TWILIO_NUMBER")

if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN or not TWILIO_NUMBER:
    raise RuntimeError(
        "Missing Twilio environment variables: "
        "TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_NUMBER"
    )

client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)


def make_emergency_call(to_number, patient_name, risk_score):
    """
    Emergency call karo — Twilio se real phone call jaayegi!
    """
    try:
        call = client.calls.create(
            twiml=f"""<Response>
                <Say voice="alice" language="en-IN">
                    Emergency Alert! Emergency Alert!
                    Patient {patient_name} needs immediate help.
                    Risk Score is {risk_score} out of 100.
                    Please call back immediately.
                    This is an automated message from ElderCare AI.
                    Emergency Alert! Please respond immediately.
                </Say>
                <Pause length="2"/>
                <Say voice="alice" language="en-IN">
                    Repeating. Patient {patient_name} needs help.
                    Risk Score {risk_score}.
                </Say>
            </Response>""",
            to=to_number,
            from_=TWILIO_NUMBER
        )

        print(f"Call initiated! SID: {call.sid}")
        return {"success": True, "call_sid": call.sid}

    except Exception as e:
        print(f"Call failed: {e}")
        return {"success": False, "error": str(e)}