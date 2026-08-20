"""
Background Monitoring Daemon — ElderCare AI
Runs in a separate thread, polls sensors every 30 seconds,
feeds data to ML pipeline, and generates alerts automatically.

Run standalone: python monitor_daemon.py
Or import and start as thread from app.py
"""
import threading
import time
import logging
from datetime import datetime
from utils.sensor_simulator import SensorSimulator
from models.ml_engine import run_full_analysis
from utils.alert_service import process_ml_result
from utils.db import get_conn, init_db

log = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO,
    format='%(asctime)s [DAEMON] %(message)s')

# Patient IDs to monitor (loaded from DB at start)
MONITORED_PATIENTS = [1, 2, 3]
POLL_INTERVAL_SEC  = 30   # Check every 30 seconds

class MonitoringDaemon:
    def __init__(self):
        self.running    = False
        self.simulators = {}
        self._thread    = None

    def start(self, background: bool = True):
        """Start the monitoring loop."""
        self.running = True
        if background:
            self._thread = threading.Thread(target=self._loop, daemon=True)
            self._thread.start()
            log.info(f"Monitoring daemon started (background). Polling every {POLL_INTERVAL_SEC}s")
        else:
            self._loop()

    def stop(self):
        self.running = False
        log.info("Monitoring daemon stopped.")

    def _get_simulator(self, patient_id: int) -> SensorSimulator:
        if patient_id not in self.simulators:
            # 20% chance of anomaly simulation for demo
            import random
            anomaly = random.random() < 0.2
            self.simulators[patient_id] = SensorSimulator(patient_id, anomaly)
        return self.simulators[patient_id]

    def _process_patient(self, patient_id: int):
        """Run one monitoring cycle for a patient."""
        sim     = self._get_simulator(patient_id)
        reading = sim.get_current_reading()

        # Run ML
        ml_result = run_full_analysis(reading)
        severity  = ml_result['combined_severity']

        log.info(
            f"Patient {patient_id} | "
            f"Inactivity: {reading['inactivity_minutes']:.0f}min | "
            f"Anomaly: {ml_result['anomaly_detection']['confidence']:.1f}% | "
            f"Risk: {ml_result['risk_scoring']['risk_score']:.0f} | "
            f"Severity: {severity.upper()}"
        )

        # Save anomaly score
        conn = get_conn()
        import json
        conn.execute("""
            INSERT INTO anomaly_scores(patient_id, score, features, model_used)
            VALUES(?,?,?,?)
        """, (patient_id,
              ml_result['anomaly_detection']['anomaly_score'],
              json.dumps(reading), 'ensemble'))
        conn.commit()
        conn.close()

        # Generate alerts if needed
        if ml_result['should_alert']:
            alerts = process_ml_result(patient_id, ml_result, reading)
            if alerts:
                log.warning(f"  ⚠️  {len(alerts)} alert(s) generated for Patient {patient_id}")

    def _loop(self):
        """Main monitoring loop."""
        while self.running:
            conn = get_conn()
            ids  = [r['id'] for r in conn.execute("SELECT id FROM patients").fetchall()]
            conn.close()

            for pid in ids:
                try:
                    self._process_patient(pid)
                except Exception as e:
                    log.error(f"Error processing patient {pid}: {e}")

            time.sleep(POLL_INTERVAL_SEC)


# ─────────────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    print("=" * 60)
    print("  ElderCare AI — Monitoring Daemon")
    print("=" * 60)
    init_db()
    daemon = MonitoringDaemon()
    daemon.start(background=False)   # Blocking mode when run directly
