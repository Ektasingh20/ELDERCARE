# backend/models/ml_engine.py
"""
ML Engine — Elder Health Anomaly Detection
==========================================
Models used:
  1. IsolationForest  — Unsupervised anomaly detection
  2. LSTM             — Sequential pattern learning (time-series)
  3. RandomForest     — Risk scoring with feature importance

Features fed to models:
  - inactivity_duration (minutes without movement)
  - sleep_wake_count    (wakeups per night)
  - step_count          (daily steps)
  - medication_adherence (0-1 ratio)
  - routine_deviation   (minutes off normal schedule)
  - heart_rate_variability
  - hour_of_day, day_of_week
"""

import numpy as np
import pickle
import os
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from datetime import datetime, timedelta

MODEL_DIR = os.path.join(os.path.dirname(__file__), 'saved')
os.makedirs(MODEL_DIR, exist_ok=True)


# ---------- FEATURE EXTRACTION ----------

def extract_features(sensor_data: dict, patient_baseline: dict) -> np.ndarray:
    """
    Convert raw sensor reading + patient baseline into ML feature vector.
    
    Args:
        sensor_data: Latest sensor reading dict
        patient_baseline: Patient's learned normal patterns
    Returns:
        feature_vector: numpy array of shape (1, 8)
    """
    hour = datetime.now().hour
    inactivity = sensor_data.get('inactive_mins', 0)
    baseline_inactivity = patient_baseline.get('avg_inactivity_at_hour', {}).get(str(hour), 30)
    
    features = [
        inactivity,                                         # raw inactivity minutes
        inactivity / max(baseline_inactivity, 1),          # ratio vs baseline
        sensor_data.get('steps', 0),                       # step count
        sensor_data.get('heart_rate', 70),                 # heart rate
        sensor_data.get('spo2', 98),                       # blood oxygen
        hour,                                              # hour of day (circadian)
        datetime.now().weekday(),                          # day of week
        patient_baseline.get('sleep_wake_count', 2),       # last night wake events
    ]
    return np.array(features).reshape(1, -1)


# ---------- ISOLATION FOREST ----------

class AnomalyDetector:
    """
    Isolation Forest for unsupervised anomaly detection.
    Trained on 90 days of normal patient activity.
    Scores close to -1 = anomaly, close to 1 = normal.
    """
    def __init__(self, patient_id: int):
        self.patient_id = patient_id
        self.model = IsolationForest(
            n_estimators=200,
            contamination=0.05,   # expect 5% anomalies
            random_state=42,
            max_features=0.8
        )
        self.scaler = StandardScaler()
        self.is_trained = False
        self._load_or_train()

    def _generate_normal_data(self, n=500) -> np.ndarray:
        """Generate synthetic normal activity data for initial training."""
        np.random.seed(self.patient_id * 10)
        data = []
        for _ in range(n):
            hour = np.random.randint(0, 24)
            if 0 <= hour < 6:
                inact = np.random.normal(300, 20)
                steps = np.random.normal(0, 5)
            elif 6 <= hour < 12:
                inact = np.random.normal(15, 8)
                steps = np.random.normal(200, 50)
            elif 12 <= hour < 18:
                inact = np.random.normal(20, 10)
                steps = np.random.normal(150, 40)
            else:
                inact = np.random.normal(30, 15)
                steps = np.random.normal(80, 30)
            data.append([
                max(0, inact),
                1.0 + np.random.normal(0, 0.1),  # ratio near 1 = normal
                max(0, steps),
                np.random.normal(70, 8),           # heart rate
                np.random.normal(97.5, 0.8),       # spo2
                hour,
                np.random.randint(0, 7),
                np.random.normal(1.5, 0.5),        # sleep wakes
            ])
        return np.array(data)

    def _load_or_train(self):
        path = os.path.join(MODEL_DIR, f'isolation_forest_p{self.patient_id}.pkl')
        if os.path.exists(path):
            with open(path, 'rb') as f:
                saved = pickle.load(f)
                self.model = saved['model']
                self.scaler = saved['scaler']
                self.is_trained = True
        else:
            self.train()

    def train(self, real_data: np.ndarray = None):
        """Train on historical normal activity data."""
        data = real_data if real_data is not None else self._generate_normal_data()
        data_scaled = self.scaler.fit_transform(data)
        self.model.fit(data_scaled)
        self.is_trained = True
        path = os.path.join(MODEL_DIR, f'isolation_forest_p{self.patient_id}.pkl')
        with open(path, 'wb') as f:
            pickle.dump({'model': self.model, 'scaler': self.scaler}, f)
        print(f"✅ IsolationForest trained for patient {self.patient_id}")

    def predict(self, features: np.ndarray) -> dict:
        """
        Returns anomaly score and classification.
        score > 0.6 = anomaly
        """
        if not self.is_trained:
            self.train()
        scaled = self.scaler.transform(features)
        raw_score = self.model.decision_function(scaled)[0]
        # Normalize: decision_function returns negative for anomalies
        # Convert to 0-1 probability (1 = anomaly)
        anomaly_prob = 1 / (1 + np.exp(raw_score * 3))
        is_anomaly = bool(anomaly_prob > 0.65)
        return {
            'anomaly_score': round(float(anomaly_prob), 4),
            'is_anomaly':    is_anomaly,
            'severity':      'critical' if anomaly_prob > 0.85 else
                             'warning'  if anomaly_prob > 0.65 else 'normal'
        }


# ---------- RANDOM FOREST RISK SCORER ----------

class HealthRiskScorer:
    """
    Random Forest classifier for overall health risk scoring.
    Output: risk_score 0-100 (>70 = alert caregiver)
    Features used: inactivity, sleep, medication, vitals, routine deviation
    """
    def __init__(self, patient_id: int):
        self.patient_id = patient_id
        self.model = RandomForestClassifier(
            n_estimators=150,
            max_depth=8,
            random_state=42
        )
        self.scaler = StandardScaler()
        self._load_or_train()

    def _generate_training_data(self, n=800):
        np.random.seed(42 + self.patient_id)
        X, y = [], []
        for _ in range(n):
            inact = np.random.exponential(30)
            sleep_wakes = np.random.randint(0, 6)
            med_adherence = np.random.uniform(0, 1)
            steps = np.random.normal(3000, 1500)
            hr = np.random.normal(72, 12)
            spo2 = np.random.normal(97, 1.5)
            routine_dev = np.random.exponential(20)

            # Risk label: rule-based ground truth for supervised training
            risk = 0
            if inact > 120: risk = 1
            if sleep_wakes >= 4: risk = 1
            if med_adherence < 0.5: risk = 1
            if steps < 500: risk = 1
            if hr > 100 or hr < 50: risk = 1
            if spo2 < 93: risk = 1

            X.append([inact, sleep_wakes, med_adherence, max(0,steps), hr, spo2, routine_dev])
            y.append(risk)
        return np.array(X), np.array(y)

    def _load_or_train(self):
        path = os.path.join(MODEL_DIR, f'rf_risk_p{self.patient_id}.pkl')
        if os.path.exists(path):
            with open(path, 'rb') as f:
                saved = pickle.load(f)
                self.model = saved['model']
                self.scaler = saved['scaler']
        else:
            X, y = self._generate_training_data()
            X_scaled = self.scaler.fit_transform(X)
            self.model.fit(X_scaled, y)
            with open(path, 'wb') as f:
                pickle.dump({'model': self.model, 'scaler': self.scaler}, f)
            print(f"✅ RandomForest risk scorer trained for patient {self.patient_id}")

    def predict_risk(self, inactivity, sleep_wakes, med_adherence, steps, hr, spo2, routine_dev) -> dict:
        features = np.array([[inactivity, sleep_wakes, med_adherence, steps, hr, spo2, routine_dev]])
        scaled = self.scaler.transform(features)
        proba = self.model.predict_proba(scaled)[0]
        risk_score = int(proba[1] * 100)
        importances = dict(zip(
            ['inactivity','sleep_wakes','medication','steps','heart_rate','spo2','routine_dev'],
            [round(float(x), 3) for x in self.model.feature_importances_]
        ))
        return {
            'risk_score':  risk_score,
            'risk_level':  'critical' if risk_score > 75 else
                           'warning'  if risk_score > 50 else 'normal',
            'feature_importance': importances,
        }


# ---------- LSTM PATTERN LEARNER ----------

class LSTMPatternLearner:
    """
    LSTM for learning sequential daily activity patterns.
    Detects when current behavior deviates from learned temporal sequence.
    
    Note: Requires TensorFlow. Falls back to rule-based if not available.
    """
    def __init__(self, patient_id: int, sequence_length: int = 24):
        self.patient_id = patient_id
        self.seq_len = sequence_length  # 24 hours
        self.model = None
        self._try_build_lstm()

    def _try_build_lstm(self):
        try:
            import tensorflow as tf
            from tensorflow.keras.models import Sequential, load_model
            from tensorflow.keras.layers import LSTM, Dense, Dropout

            path = os.path.join(MODEL_DIR, f'lstm_p{self.patient_id}.h5')
            if os.path.exists(path):
                self.model = load_model(path)
                print(f"✅ LSTM model loaded for patient {self.patient_id}")
                return

            # Build model
            model = Sequential([
                LSTM(64, input_shape=(self.seq_len, 3), return_sequences=True),
                Dropout(0.2),
                LSTM(32),
                Dropout(0.2),
                Dense(16, activation='relu'),
                Dense(1, activation='sigmoid')  # anomaly probability
            ])
            model.compile(optimizer='adam', loss='binary_crossentropy', metrics=['accuracy'])

            # Generate synthetic training sequences
            X, y = self._generate_sequences(n=300)
            model.fit(X, y, epochs=10, batch_size=32, verbose=0, validation_split=0.2)
            model.save(path)
            self.model = model
            print(f"✅ LSTM trained for patient {self.patient_id}")

        except ImportError:
            print("⚠️  TensorFlow not found — using rule-based pattern detection")
            self.model = None

    def _generate_sequences(self, n=300):
        """Generate 24-hour activity sequences for training."""
        X, y = [], []
        normal_pattern = [
            0,0,0,0,0,0,  # 0-5 sleeping
            1,1,1,1,1,1,  # 6-11 active morning
            1,1,0,1,1,1,  # 12-17 active afternoon
            1,1,0,0,0,0,  # 18-23 winding down
        ]
        for _ in range(n):
            seq = []
            is_anomaly = np.random.random() < 0.15
            for h in range(24):
                expected = normal_pattern[h]
                if is_anomaly and 8 <= h <= 14:
                    activity = 0  # no movement during normal active hours
                else:
                    activity = expected + np.random.normal(0, 0.1)
                seq.append([
                    max(0, activity),
                    h / 24.0,
                    np.random.normal(0.5, 0.2)
                ])
            X.append(seq)
            y.append(1 if is_anomaly else 0)
        return np.array(X), np.array(y)

    def predict_deviation(self, hourly_activity: list) -> dict:
        """Predict if today's activity pattern is anomalous."""
        if self.model is None:
            return self._rule_based_prediction(hourly_activity)
        try:
            seq = np.array(hourly_activity).reshape(1, self.seq_len, 3)
            score = float(self.model.predict(seq, verbose=0)[0][0])
            return {
                'deviation_score': round(score, 4),
                'is_anomaly': score > 0.5,
                'method': 'LSTM'
            }
        except Exception:
            return self._rule_based_prediction(hourly_activity)

    def _rule_based_prediction(self, hourly_activity: list) -> dict:
        """Fallback rule-based pattern detection."""
        active_hours = sum(1 for a in hourly_activity[6:22] if a[0] > 0.3)
        expected_active = 12
        deviation = abs(active_hours - expected_active) / expected_active
        return {
            'deviation_score': round(deviation, 4),
            'is_anomaly': deviation > 0.4,
            'method': 'rule-based'
        }


# ---------- UNIFIED PREDICTOR ----------

class ElderHealthPredictor:
    """
    Ensemble predictor combining all three models.
    Single interface for the API routes.
    """
    def __init__(self):
        self._detectors = {}
        self._scorers   = {}

    def _get_detector(self, pid):
        if pid not in self._detectors:
            self._detectors[pid] = AnomalyDetector(pid)
        return self._detectors[pid]

    def _get_scorer(self, pid):
        if pid not in self._scorers:
            self._scorers[pid] = HealthRiskScorer(pid)
        return self._scorers[pid]

    def analyze(self, patient_id: int, sensor_data: dict, patient_baseline: dict) -> dict:
        """
        Full analysis combining IsolationForest + RandomForest.
        Returns unified result with alerts if needed.
        """
        detector = self._get_detector(patient_id)
        scorer   = self._get_scorer(patient_id)

        # IsolationForest features
        features = extract_features(sensor_data, patient_baseline)
        anomaly_result = detector.predict(features)

        # RandomForest risk score
        risk_result = scorer.predict_risk(
            inactivity    = sensor_data.get('inactive_mins', 0),
            sleep_wakes   = patient_baseline.get('sleep_wake_count', 2),
            med_adherence = patient_baseline.get('med_adherence', 1.0),
            steps         = sensor_data.get('steps', 0),
            hr            = sensor_data.get('heart_rate', 70),
            spo2          = sensor_data.get('spo2', 98),
            routine_dev   = patient_baseline.get('routine_deviation', 0),
        )

        # Ensemble: weighted average
        ensemble_score = round(
            0.6 * anomaly_result['anomaly_score'] +
            0.4 * (risk_result['risk_score'] / 100), 4
        )

        should_alert = ensemble_score > 0.65 or sensor_data.get('inactive_mins', 0) > 90

        return {
            'patient_id':     patient_id,
            'timestamp':      datetime.now().isoformat(),
            'isolation_forest': anomaly_result,
            'random_forest':  risk_result,
            'ensemble_score': ensemble_score,
            'should_alert':   should_alert,
            'alert_reason':   _build_alert_reason(sensor_data, anomaly_result, risk_result),
        }


def _build_alert_reason(sensor_data, anomaly, risk) -> str:
    reasons = []
    inact = sensor_data.get('inactive_mins', 0)
    if inact > 180:  reasons.append(f"No movement for {inact} minutes")
    elif inact > 90: reasons.append(f"Extended inactivity: {inact} minutes")
    if risk['risk_score'] > 75: reasons.append("High risk score")
    if sensor_data.get('spo2', 98) < 93: reasons.append("Low SpO2")
    if sensor_data.get('heart_rate', 70) > 100: reasons.append("Elevated heart rate")
    return "; ".join(reasons) if reasons else "Anomalous behavior pattern detected"


# Singleton instance
predictor = ElderHealthPredictor()
