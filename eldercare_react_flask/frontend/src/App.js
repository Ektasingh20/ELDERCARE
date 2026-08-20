// src/App.js
import React, { useState, useEffect } from 'react';
import Dashboard    from './pages/Dashboard';
import ActivityPage from './pages/ActivityPage';
import MLPage       from './pages/MLPage';
import AlertsPage   from './pages/AlertsPage';
import AdminPage    from './pages/AdminPage';
import { useSocket }   from './hooks/useSocket';
import { getPatients } from './utils/api';
import './App.css';

const TABS = [
  { id:'dashboard', label:'📊 Dashboard'   },
  { id:'activity',  label:'🏃 Activity Log' },
  { id:'ml',        label:'🤖 ML Model'     },
  { id:'alerts',    label:'🔔 Alerts'       },
  { id:'admin',     label:'⚙️ Admin Panel'  },
];

const DEMO_PATIENTS = [
  { id:1, name:'Ramesh Kumar', age:74, location:'45, Shastri Nagar, Jaipur', caregiver_name:'Raj Kumar (Beta)', caregiver_phone:'9876543210', conditions:'Diabetes, Hypertension' },
  { id:2, name:'Savita Devi',  age:68, location:'12, Civil Lines, Ajmer',   caregiver_name:'Priya Sharma (Beti)', caregiver_phone:'9812345678', conditions:'Arthritis'              },
  { id:3, name:'Mohan Lal',    age:81, location:'7, Subhash Nagar, Jodhpur',caregiver_name:'Deepak Lal (Beta)', caregiver_phone:'9898989898', conditions:'Heart Disease'          },
];

export default function App() {
  const [tab, setTab]                  = useState('dashboard');
  const [patients, setPatients]        = useState(DEMO_PATIENTS);
  const [selectedPatient, setSelected] = useState(1);
  const { connected, sensorData }      = useSocket();

  useEffect(() => {
    getPatients()
      .then(r => { if (r.data?.length) setPatients(r.data); })
      .catch(() => {});
  }, []);

  const patient = patients.find(p => p.id === selectedPatient) || patients[0];

  return (
    <div style={{ minHeight:'100vh' }}>

      <header className="header">
        <div className="logo">🧠 ElderCare <span>AI</span></div>
        <div className="header-right">
          <div className={`live-badge ${connected ? '' : 'off'}`}>
            <span className="live-dot" />
            {connected ? 'LIVE' : 'OFFLINE'}
          </div>
          <Clock />
        </div>
      </header>

      <nav className="tabs">
        {TABS.map(t => (
          <button key={t.id} className={`tab ${tab===t.id?'active':''}`} onClick={()=>setTab(t.id)}>
            {t.label}
          </button>
        ))}
      </nav>

      <div className="main">
        {tab==='dashboard' && <Dashboard patients={patients} selectedPatient={selectedPatient} setSelectedPatient={setSelected} sensorData={sensorData} />}
        {tab==='activity'  && <ActivityPage patient={patient} />}
        {tab==='ml'        && <MLPage />}
        {tab==='alerts'    && <AlertsPage patient={patient} />}
        {tab==='admin'     && <AdminPage patients={patients} setPatients={setPatients} />}
      </div>
    </div>
  );
}

function Clock() {
  const [t, setT] = useState(new Date().toLocaleTimeString('en-IN'));
  useEffect(() => {
    const id = setInterval(() => setT(new Date().toLocaleTimeString('en-IN')), 1000);
    return () => clearInterval(id);
  }, []);
  return <span className="clock">{t}</span>;
}
