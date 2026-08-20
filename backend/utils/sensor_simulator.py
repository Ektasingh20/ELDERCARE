# backend/utils/sensor_simulator.py
"""
Simulates real IoT sensor data.
In production, replace with actual sensor integrations:
  - PIR motion sensors (GPIO on Raspberry Pi)
  - Wearable device APIs (Fitbit, Mi Band)
  - Smart medication dispenser
  - Door/contact sensors
"""
import random
import math
from datetime import datetime

class SensorSimulator:
    def __init__(self):
        self.patient_states = {
            1: {'location': 'bedroom', 'last_move': 0,   'inactive_mins': 222},
            2: {'location': 'living_room', 'last_move': 5, 'inactive_mins': 5},
            3: {'location': 'kitchen', 'last_move': 12,  'inactive_mins': 12},
        }

    def get_reading(self, patient_id):
        """Generate a realistic sensor reading for a patient."""
        hour = datetime.now().hour
        state = self.patient_states[patient_id]

        # Simulate movement based on time of day
        active_prob = self._activity_probability(hour)
        if random.random() < active_prob:
            locations = ['bedroom','bathroom','kitchen','living_room','outdoor']
            state['location'] = random.choice(locations)
            state['last_move'] = 0
            if patient_id == 1:
                state['inactive_mins'] = max(0, state['inactive_mins'] - 5)
        else:
            state['inactive_mins'] += 5

        # Heart rate varies by activity
        base_hr = {'bedroom': 62, 'bathroom': 75, 'kitchen': 78, 'living_room': 70, 'outdoor': 92}
        hr = base_hr.get(state['location'], 70) + random.randint(-5, 5)

        return {
            'patient_id':     patient_id,
            'timestamp':      datetime.now().isoformat(),
            'location':       state['location'],
            'inactive_mins':  state['inactive_mins'],
            'heart_rate':     hr,
            'spo2':           round(random.uniform(95.5, 99.0), 1),
            'temperature':    round(random.uniform(97.8, 99.2), 1),
            'steps':          random.randint(0, 50) if active_prob > 0.5 else 0,
            'door_sensor':    random.choice([True, False]),
            'bed_occupied':   state['location'] == 'bedroom',
        }

    def _activity_probability(self, hour):
        """Probability of activity based on hour (circadian rhythm model)."""
        if 0 <= hour < 6:    return 0.05
        if 6 <= hour < 8:    return 0.70
        if 8 <= hour < 12:   return 0.80
        if 12 <= hour < 14:  return 0.75
        if 14 <= hour < 17:  return 0.60
        if 17 <= hour < 20:  return 0.70
        if 20 <= hour < 22:  return 0.40
        return 0.10
