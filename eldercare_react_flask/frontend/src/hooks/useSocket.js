// src/hooks/useSocket.js
import { useState, useEffect, useRef } from 'react';

export function useSocket() {
  const [connected, setConnected] = useState(false);
  const [sensorData, setSensorData] = useState({});
  const wsRef = useRef(null);

  useEffect(() => {
    const ws = new WebSocket('ws://localhost:5000');
    wsRef.current = ws;
    ws.onopen    = () => setConnected(true);
    ws.onclose   = () => setConnected(false);
    ws.onerror   = () => setConnected(false);
    ws.onmessage = e => {
      try {
        const d = JSON.parse(e.data);
        if (d.patient_id) setSensorData(prev => ({ ...prev, [d.patient_id]: d }));
      } catch {}
    };
    return () => ws.close();
  }, []);

  return { connected, sensorData };
}
