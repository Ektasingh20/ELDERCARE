// src/hooks/useSocket.js
import { useState, useEffect, useRef } from 'react';

export function useSocket() {
  const [connected, setConnected]   = useState(false);
  const [sensorData, setSensorData] = useState({});
  const timerRef = useRef(null);

  useEffect(() => {
    // Poll backend every 5 seconds instead of WebSocket
    const checkStatus = async () => {
      try {
        const res = await fetch('http://localhost:5000/api/status');
        if (res.ok) {
          setConnected(true);
        } else {
          setConnected(false);
        }
      } catch {
        setConnected(false);
      }
    };

    const pollSensor = async () => {
      try {
        const res = await fetch('http://localhost:5000/api/sensor/latest');
        if (res.ok) {
          const data = await res.json();
          if (data && data.patient_id) {
            setSensorData(prev => ({ ...prev, [data.patient_id]: data }));
          }
        }
      } catch {}
    };

    checkStatus();
    timerRef.current = setInterval(() => {
      checkStatus();
      pollSensor();
    }, 5000);

    return () => clearInterval(timerRef.current);
  }, []);

  return { connected, sensorData };
}