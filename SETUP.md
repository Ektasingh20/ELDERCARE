# ElderCare AI — Complete Setup Guide

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        ElderCare AI System                      │
├───────────────────┬─────────────────────┬───────────────────────┤
│   IoT Sensors     │    ML Engine         │   React Dashboard     │
│                   │                     │                       │
│ • PIR Motion      │ • Isolation Forest  │ • Real-time vitals    │
│ • Door Sensors    │   (anomaly detect)  │ • Activity timeline   │
│ • Smart Bed       │ • LSTM Network      │ • ML risk scores      │
│ • Wearable        │   (pattern learn)   │ • Alert management    │
│   (HR, SpO2)      │ • Random Forest     │ • Caregiver notifs    │
│ • Med Dispenser   │   (risk scoring)    │                       │
└───────────────────┴─────────────────────┴───────────────────────┘
         │                    │                       │
         └────────────────────▼───────────────────────┘
                    Flask API + WebSocket
                    SQLite Database
```

---

## Prerequisites

- Python 3.9+
- Node.js 18+
- pip, npm

---

## Step 1: Clone / Download Project

```bash
# Your project is already structured like:
eldercare/
├── backend/
├── frontend/
├── ml/
└── SETUP.md
```

---

## Step 2: Backend Setup

```bash
cd eldercare/backend

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\activate           # Windows

# Install dependencies
pip install -r requirements.txt

# Optional: Install TensorFlow for LSTM model
pip install tensorflow

# Copy env file and configure
cp .env.example .env
# Edit .env and add your Twilio credentials for real SMS alerts
```

---

## Step 3: Configure Environment Variables

Edit `backend/.env`:

```env
# Twilio SMS (get free account at twilio.com)
TWILIO_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_AUTH=your_auth_token
TWILIO_PHONE=+1xxxxxxxxxx

# App
SECRET_KEY=your-random-secret-key
```

---

## Step 4: Train ML Models

```bash
cd eldercare/ml/training

# This generates training data and trains all models
# Saves model files to backend/models/saved/
python train_models.py
```

**Expected output:**
```
IsolationForest trained for patient 1 ✅
RandomForest trained for patient 1 ✅
LSTM trained for patient 1 ✅
... (for patients 2 and 3)
```

---

## Step 5: Start Backend Server

```bash
cd eldercare/backend
python app.py
```

Backend runs at: **http://localhost:5000**

Test it:
```bash
curl http://localhost:5000/api/health
# {"status": "ok", "service": "ElderCare AI Backend"}
```

---

## Step 6: Start Frontend

```bash
cd eldercare/frontend
npm install
npm start
```

Dashboard opens at: **http://localhost:3000**

---

## API Endpoints Reference

### Patients
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/patients/` | List all patients |
| GET | `/api/patients/{id}` | Full patient data + vitals + meds |
| POST | `/api/patients/{id}/analyze` | Run ML analysis on sensor data |
| POST | `/api/patients/{id}/vitals` | Save new vitals reading |

### Alerts
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/alerts/` | All alerts |
| GET | `/api/alerts/?patient_id=1` | Alerts for patient |
| PUT | `/api/alerts/{id}/resolve` | Mark alert as resolved |
| POST | `/api/alerts/trigger` | Manually trigger an alert |

### Activity
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/activity/{pid}?days=7` | Activity logs |
| POST | `/api/activity/{pid}/log` | Log new activity event |
| GET | `/api/activity/{pid}/summary` | Daily summary |

---

## Connecting Real Hardware

### Raspberry Pi + PIR Motion Sensor

```python
# hardware/motion_sensor.py
import RPi.GPIO as GPIO
import requests
import time

SENSOR_PIN = 18
PATIENT_ID = 1

GPIO.setmode(GPIO.BCM)
GPIO.setup(SENSOR_PIN, GPIO.IN)

last_motion = time.time()

def report_motion():
    requests.post(f'http://localhost:5000/api/activity/{PATIENT_ID}/log', json={
        'event_type': 'motion_detected',
        'duration_minutes': 0,
        'location': 'living_room',
        'is_anomaly': 0,
        'anomaly_score': 0.0,
    })

while True:
    if GPIO.input(SENSOR_PIN):
        report_motion()
        last_motion = time.time()
    
    inactive_mins = (time.time() - last_motion) / 60
    if inactive_mins > 90:
        requests.post('http://localhost:5000/api/alerts/trigger', json={
            'patient_id': PATIENT_ID,
            'alert_type': 'inactivity',
            'severity': 'critical',
            'message': f'No movement for {int(inactive_mins)} minutes',
            'anomaly_score': min(0.99, inactive_mins / 200),
        })
    time.sleep(30)
```

### Fitbit / Mi Band Integration

```python
# hardware/wearable_sync.py
# Fitbit Web API (requires Fitbit developer account)
import fitbit
import requests

client = fitbit.Fitbit('CLIENT_ID', 'CLIENT_SECRET', access_token='TOKEN')

def sync_vitals(patient_id):
    heartrate = client.intraday_time_series('activities/heart', detail_level='1min')
    hr = heartrate['activities-heart-intraday']['dataset'][-1]['value']
    
    requests.post(f'http://localhost:5000/api/patients/{patient_id}/vitals', json={
        'heart_rate': hr,
        'spo2': 97.5,
        'temperature': 98.6,
        'steps': 2500,
    })
```

---

## Deployment (Production)

### With Docker

```yaml
# docker-compose.yml
version: '3.8'
services:
  backend:
    build: ./backend
    ports:
      - "5000:5000"
    environment:
      - TWILIO_SID=${TWILIO_SID}
      - TWILIO_AUTH=${TWILIO_AUTH}
    volumes:
      - ./backend/eldercare.db:/app/eldercare.db
  
  frontend:
    build: ./frontend
    ports:
      - "80:80"
    depends_on:
      - backend
```

```bash
docker-compose up --build
```

---

## ML Model Retraining

Models auto-retrain as more patient data accumulates.
To manually retrain:

```bash
cd eldercare/ml/training
python train_models.py --patient-id 1 --days 90
```

---

## Tech Stack Summary

| Layer | Technology |
|-------|-----------|
| Backend API | Python Flask + Flask-SocketIO |
| Database | SQLite (dev) / PostgreSQL (prod) |
| ML Framework | scikit-learn, TensorFlow/Keras |
| Anomaly Detection | Isolation Forest |
| Pattern Learning | LSTM Neural Network |
| Risk Scoring | Random Forest |
| Real-time | WebSocket (Socket.IO) |
| Frontend | React 18, Recharts |
| SMS Alerts | Twilio |
| Hardware | Raspberry Pi + PIR sensors |
| Wearable | Fitbit / Mi Band API |
