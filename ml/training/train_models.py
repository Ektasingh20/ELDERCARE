#!/usr/bin/env python3
"""
ml/training/train_models.py
===========================
Standalone script to train all ML models for ElderCare AI.
Run this first to generate saved model files.

Usage:
    cd eldercare/ml/training
    python train_models.py

What this does:
  1. Generates synthetic historical activity data for each patient
  2. Trains Isolation Forest for anomaly detection
  3. Trains Random Forest for risk scoring
  4. Evaluates models and prints metrics
  5. Saves trained models to backend/models/saved/
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../backend'))

import numpy as np
import pickle
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.metrics import classification_report, confusion_matrix
import warnings
warnings.filterwarnings('ignore')

SAVE_DIR = os.path.join(os.path.dirname(__file__), '../../backend/models/saved')
os.makedirs(SAVE_DIR, exist_ok=True)


def generate_activity_dataset(patient_id: int, n_normal=800, n_anomaly=60):
    """
    Generate realistic elder activity dataset.
    
    Features:
      0: inactivity_minutes      (how long without movement)
      1: inactivity_ratio        (vs normal baseline for that hour)
      2: step_count              (steps in the last hour)
      3: heart_rate              (beats per minute)
      4: spo2                    (blood oxygen %)
      5: hour_of_day             (0-23)
      6: day_of_week             (0-6)
      7: sleep_wake_count        (wakeups last night)
    """
    np.random.seed(patient_id * 100)
    X, y = [], []

    # Normal samples
    for _ in range(n_normal):
        hour = np.random.randint(0, 24)
        if 0 <= hour < 6:     # sleeping
            inact = np.random.normal(300, 30)
            steps = max(0, np.random.normal(0, 5))
        elif 6 <= hour < 12:  # active morning
            inact = np.random.normal(15, 8)
            steps = max(0, np.random.normal(250, 60))
        elif 12 <= hour < 18: # afternoon
            inact = np.random.normal(20, 10)
            steps = max(0, np.random.normal(180, 50))
        else:                  # evening
            inact = np.random.normal(35, 15)
            steps = max(0, np.random.normal(100, 40))

        X.append([
            max(0, inact),
            np.random.normal(1.0, 0.15),  # ratio ≈ 1 = normal
            steps,
            np.random.normal(70, 8),
            np.random.normal(97.5, 0.7),
            hour,
            np.random.randint(0, 7),
            np.random.choice([1, 2], p=[0.6, 0.4]),
        ])
        y.append(0)

    # Anomaly samples (different types)
    anomaly_types = ['no_movement', 'night_wandering', 'fall_risk', 'prolonged_rest']
    for _ in range(n_anomaly):
        atype = np.random.choice(anomaly_types)
        hour = np.random.randint(6, 22)

        if atype == 'no_movement':
            inact = np.random.normal(200, 40)  # hours of inactivity
            steps = max(0, np.random.normal(5, 5))
        elif atype == 'night_wandering':
            hour = np.random.randint(0, 5)
            inact = np.random.normal(0, 5)
            steps = np.random.normal(200, 50)
        elif atype == 'fall_risk':
            inact = np.random.normal(10, 5)
            steps = max(0, np.random.normal(20, 10))
        else:
            inact = np.random.normal(120, 30)
            steps = max(0, np.random.normal(10, 10))

        X.append([
            max(0, inact),
            np.random.normal(3.5, 0.8),   # ratio >> 1 = anomalous
            steps,
            np.random.normal(85, 15),
            np.random.normal(96, 1.5),
            hour,
            np.random.randint(0, 7),
            np.random.choice([3, 4, 5], p=[0.5, 0.3, 0.2]),
        ])
        y.append(1)

    return np.array(X), np.array(y)


def train_isolation_forest(patient_id: int, X_normal: np.ndarray):
    """Train unsupervised Isolation Forest on normal data only."""
    print(f"\n🌲 Training Isolation Forest for Patient {patient_id}...")
    
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_normal)

    model = IsolationForest(
        n_estimators=200,
        contamination=0.05,
        max_features=0.8,
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_scaled)

    # Quick evaluation: should mostly predict normal as normal
    scores = model.decision_function(X_scaled)
    print(f"   Mean decision score (higher=more normal): {scores.mean():.3f}")

    path = os.path.join(SAVE_DIR, f'isolation_forest_p{patient_id}.pkl')
    with open(path, 'wb') as f:
        pickle.dump({'model': model, 'scaler': scaler}, f)
    print(f"   ✅ Saved to {path}")
    return model, scaler


def train_random_forest(patient_id: int, X: np.ndarray, y: np.ndarray):
    """Train supervised Random Forest risk classifier."""
    print(f"\n🌳 Training Random Forest for Patient {patient_id}...")

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    X_train, X_test, y_train, y_test = train_test_split(X_scaled, y, test_size=0.2, random_state=42, stratify=y)

    model = RandomForestClassifier(
        n_estimators=150,
        max_depth=8,
        min_samples_leaf=3,
        class_weight='balanced',
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    print(f"\n   Classification Report:")
    print(classification_report(y_test, y_pred, target_names=['Normal', 'Anomaly'], indent=6))

    cv_scores = cross_val_score(model, X_scaled, y, cv=5, scoring='f1')
    print(f"   Cross-val F1: {cv_scores.mean():.3f} ± {cv_scores.std():.3f}")

    feature_names = ['inactivity', 'inactivity_ratio', 'steps', 'heart_rate', 'spo2', 'hour', 'weekday', 'sleep_wakes']
    importances = sorted(zip(feature_names, model.feature_importances_), key=lambda x: -x[1])
    print(f"   Top features: {', '.join(f'{n}({v:.2f})' for n,v in importances[:4])}")

    path = os.path.join(SAVE_DIR, f'rf_risk_p{patient_id}.pkl')
    with open(path, 'wb') as f:
        pickle.dump({'model': model, 'scaler': scaler}, f)
    print(f"   ✅ Saved to {path}")
    return model, scaler


def train_lstm(patient_id: int):
    """Train LSTM for sequence pattern detection (requires TensorFlow)."""
    try:
        import tensorflow as tf
        from tensorflow.keras.models import Sequential
        from tensorflow.keras.layers import LSTM, Dense, Dropout
        from tensorflow.keras.callbacks import EarlyStopping
    except ImportError:
        print(f"\n⚠️  TensorFlow not installed — skipping LSTM for Patient {patient_id}")
        print("   Install with: pip install tensorflow")
        return

    print(f"\n🧬 Training LSTM for Patient {patient_id}...")
    np.random.seed(patient_id)

    # Generate 24-hour activity sequences
    SEQ_LEN = 24
    normal_pattern = [0]*6 + [1]*6 + [1]*6 + [0]*6  # sleep/wake pattern
    
    X, y = [], []
    for _ in range(500):
        is_anom = np.random.random() < 0.15
        seq = []
        for h in range(SEQ_LEN):
            base = normal_pattern[h]
            if is_anom and 8 <= h <= 14:
                activity = max(0, np.random.normal(0.05, 0.05))
            else:
                activity = max(0, base + np.random.normal(0, 0.15))
            seq.append([activity, h / 24.0, np.random.normal(0.5, 0.15)])
        X.append(seq)
        y.append(1 if is_anom else 0)

    X, y = np.array(X), np.array(y)

    model = Sequential([
        LSTM(64, input_shape=(SEQ_LEN, 3), return_sequences=True),
        Dropout(0.2),
        LSTM(32),
        Dropout(0.2),
        Dense(16, activation='relu'),
        Dense(1, activation='sigmoid'),
    ])
    model.compile(optimizer='adam', loss='binary_crossentropy', metrics=['accuracy'])

    es = EarlyStopping(patience=3, restore_best_weights=True)
    history = model.fit(X, y, epochs=20, batch_size=32, validation_split=0.2,
                        callbacks=[es], verbose=0)

    val_acc = max(history.history['val_accuracy'])
    print(f"   Best val accuracy: {val_acc:.3f}")

    path = os.path.join(SAVE_DIR, f'lstm_p{patient_id}.h5')
    model.save(path)
    print(f"   ✅ Saved to {path}")


if __name__ == '__main__':
    print("=" * 55)
    print("  ElderCare AI — ML Training Script")
    print("=" * 55)

    for patient_id in [1, 2, 3]:
        print(f"\n{'='*40}")
        print(f"  Patient {patient_id}")
        print(f"{'='*40}")

        X, y = generate_activity_dataset(patient_id)
        X_normal = X[y == 0]  # Only normal data for IsolationForest

        train_isolation_forest(patient_id, X_normal)
        train_random_forest(patient_id, X, y)
        train_lstm(patient_id)  # Optional; requires TensorFlow

    print("\n" + "=" * 55)
    print("  ✅ All models trained and saved!")
    print(f"  📁 Location: {SAVE_DIR}")
    print("=" * 55)
