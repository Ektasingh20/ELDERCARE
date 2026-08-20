// src/pages/Dashboard.js
import React, { useState, useEffect } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

const P_COLORS = ['#58a6ff','#3fb950','#d29922','#bc8cff'];

function makeHR()   { return Array.from({length:18},(_,i)=>({ t:`${8+i}:00`, v: 65+Math.floor(Math.random()*28) })); }
function makeSpO2() { return Array.from({length:18},(_,i)=>({ t:`${8+i}:00`, v: parseFloat((95.5+Math.random()*3).toFixed(1)) })); }

// 📞 Twilio Emergency Call
async function makeTwilioCall(phone, patientName, riskScore) {
  try {
    const res = await fetch('http://localhost:5000/api/emergency-call', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ phone, patient_name: patientName, risk_score: riskScore })
    });
    const data = await res.json();
    return data.success;
  } catch(e) {
    console.error('Call failed:', e);
    return false;
  }
}

// 🔊 Siren sound using Web Audio API
function playSiren() {
  try {
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    const duration = 3; // seconds
    const times = [0, 0.5, 1.0, 1.5, 2.0, 2.5];
    times.forEach(t => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.frequency.setValueAtTime(800, ctx.currentTime + t);
      osc.frequency.linearRampToValueAtTime(1400, ctx.currentTime + t + 0.25);
      osc.frequency.linearRampToValueAtTime(800, ctx.currentTime + t + 0.5);
      gain.gain.setValueAtTime(0.7, ctx.currentTime + t);
      gain.gain.exponentialRampToValueAtTime(0.01, ctx.currentTime + t + 0.45);
      osc.start(ctx.currentTime + t);
      osc.stop(ctx.currentTime + t + 0.5);
    });
  } catch(e) { console.log('Audio not supported', e); }
}

export default function Dashboard({ patients, selectedPatient, setSelectedPatient, sensorData }) {
  const [hrData]   = useState(makeHR);
  const [spo2Data] = useState(makeSpO2);
  const [sirenActive, setSirenActive] = useState(false);
  const [sirenMuted, setSirenMuted]   = useState(false);
  const [callActive, setCallActive]   = useState(false);
  const [callStatus, setCallStatus]   = useState('');
  const [showCallPopup, setShowCallPopup] = useState(false);
  const remoteAudioRef = React.useRef(null);
  const prevRiskRef = React.useRef(0);

  const live = (sensorData && sensorData[selectedPatient]) || {};

  // Har patient ka alag default data
  const defaults = {
    1: { heart_rate: 82, spo2: 96.8, inactive_mins: 45, steps: 1240, risk_score: 35 },
    2: { heart_rate: 74, spo2: 98.1, inactive_mins: 18, steps: 890,  risk_score: 22 },
    3: { heart_rate: 91, spo2: 95.2, inactive_mins: 95, steps: 320,  risk_score: 75 },
  };
  const def = defaults[selectedPatient] || defaults[1];

  const hr          = live.heart_rate    || def.heart_rate;
  const spo2        = live.spo2          || def.spo2;
  const inactive    = live.inactive_mins || def.inactive_mins;
  const steps       = live.steps         || def.steps;
  const riskScore   = live.risk_score    || def.risk_score;
  const riskColor   = riskScore >= 70 ? 'var(--red)' : riskScore >= 40 ? 'var(--yellow)' : 'var(--green)';
  const riskLabel   = riskScore >= 70 ? '🔴 High Risk' : riskScore >= 40 ? '🟡 Moderate' : '🟢 Low Risk';

  const patient = patients.find(p=>p.id===selectedPatient) || patients[0];

  // 🚨 Siren + Call trigger — jab risk >= 70 ho
  useEffect(() => {
    if (riskScore >= 70 && prevRiskRef.current < 70 && !sirenMuted) {
      setSirenActive(true);
      playSiren();
      setShowCallPopup(true); // Call popup dikhao
      const interval = setInterval(() => {
        if (!sirenMuted) playSiren();
      }, 8000);
      return () => clearInterval(interval);
    }
    if (riskScore < 70) {
      setSirenActive(false);
      setShowCallPopup(false);
    }
    prevRiskRef.current = riskScore;
  }, [riskScore, sirenMuted]);

  // 📞 Call handlers
  const handleStartCall = async () => {
    setCallStatus('Calling... 📞');
    setCallActive(true);
    setShowCallPopup(false);
    const success = await makeTwilioCall(
      patient?.caregiver_phone || '+918890117153',
      patient?.name,
      riskScore
    );
    if (success) {
      setCallStatus('Call Initiated ✅ Mam ke phone pe call ja rahi hai!');
    } else {
      setCallStatus('Call failed ❌ Backend check karo');
      setTimeout(() => { setCallActive(false); setCallStatus(''); }, 3000);
    }
  };

  const handleEndCall = () => {
    setCallActive(false);
    setCallStatus('');
  };

  return (
    <div>
      {/* 🔇 Hidden audio element for remote call */}
      {/* 📞 CALL POPUP */}
      {showCallPopup && !callActive && (
        <div style={{
          position:'fixed', top:0, left:0, right:0, bottom:0,
          background:'rgba(0,0,0,0.8)', zIndex:1000,
          display:'flex', alignItems:'center', justifyContent:'center'
        }}>
          <div style={{
            background:'#161b22', border:'2px solid #ff4444',
            borderRadius:16, padding:32, textAlign:'center', maxWidth:380
          }}>
            <div style={{ fontSize:48, marginBottom:12 }}>🚨📞</div>
            <div style={{ color:'#ff4444', fontSize:20, fontWeight:700, marginBottom:8 }}>
              Emergency! Call Family?
            </div>
            <div style={{ color:'#ccc', fontSize:14, marginBottom:24 }}>
              {patient?.name} ka risk score {riskScore}/100 hai!<br/>
              {patient?.caregiver_name || 'Family Member'} ko abhi call karein?
            </div>
            <div style={{ display:'flex', gap:12, justifyContent:'center' }}>
              <button onClick={handleStartCall} style={{
                background:'#238636', color:'#fff', border:'none',
                borderRadius:8, padding:'12px 24px', cursor:'pointer',
                fontWeight:700, fontSize:15
              }}>📞 Emergency Call Karo</button>
              <button onClick={() => setShowCallPopup(false)} style={{
                background:'#333', color:'#fff', border:'none',
                borderRadius:8, padding:'12px 24px', cursor:'pointer',
                fontWeight:700, fontSize:15
              }}>✖ Baad Mein</button>
            </div>
          </div>
        </div>
      )}

      {/* 📞 ACTIVE CALL BAR */}
      {callActive && (
        <div style={{
          background:'#0d2a0d', border:'2px solid #3fb950',
          borderRadius:12, padding:'12px 20px', marginBottom:14,
          display:'flex', alignItems:'center', justifyContent:'space-between'
        }}>
          <div style={{ display:'flex', alignItems:'center', gap:12 }}>
            <span style={{ fontSize:24 }}>📞</span>
            <div>
              <div style={{ color:'#3fb950', fontWeight:700 }}>
                📞 Calling — {patient?.caregiver_name || 'Family Member'}
              </div>
              <div style={{ color:'#aaa', fontSize:12 }}>{callStatus}</div>
            </div>
          </div>
          <button onClick={handleEndCall} style={{
            background:'#ff4444', color:'#fff', border:'none',
            borderRadius:8, padding:'8px 16px', cursor:'pointer', fontWeight:700
          }}>📵 End Call</button>
        </div>
      )}

      {/* 🚨 SIREN ALERT BANNER */}
      {sirenActive && (
        <div style={{
          background: '#ff000022',
          border: '2px solid #ff4444',
          borderRadius: 12,
          padding: '14px 20px',
          marginBottom: 16,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          animation: 'pulse 1s infinite',
        }}>
          <div style={{ display:'flex', alignItems:'center', gap:12 }}>
            <span style={{ fontSize: 28 }}>🚨</span>
            <div>
              <div style={{ color:'#ff4444', fontWeight:700, fontSize:16 }}>
                EMERGENCY ALERT — {patient?.name}
              </div>
              <div style={{ color:'#ff8888', fontSize:13 }}>
                Risk Score {riskScore}/100 — Siren Active! Padosi ko alert bheja ja raha hai!
              </div>
            </div>
          </div>
          <button onClick={() => { setSirenMuted(true); setSirenActive(false); }} style={{
            background: '#ff4444', color: '#fff', border: 'none',
            borderRadius: 8, padding: '8px 16px', cursor: 'pointer', fontWeight: 700,
          }}>
            🔇 Mute Siren
          </button>
        </div>
      )}

      {/* 🔊 TEST SIREN BUTTON */}
      <div style={{ display:"flex", justifyContent:"flex-end", marginBottom:8 }}>
        <button onClick={() => { setSirenActive(true); setSirenMuted(false); playSiren(); }} style={{
          background:"#ff444422", border:"1px solid #ff4444", color:"#ff4444",
          borderRadius:8, padding:"6px 14px", cursor:"pointer", fontSize:12, fontWeight:600
        }}>🔊 Test Siren</button>
      </div>

      {/* Patient selector */}
      <div style={{ display:'flex', gap:10, marginBottom:20, flexWrap:'wrap' }}>
        {patients.map((p,i) => (
          <button key={p.id} onClick={()=>setSelectedPatient(p.id)} style={{
            display:'flex', alignItems:'center', gap:10, padding:'10px 16px',
            borderRadius:10, cursor:'pointer', border:`1px solid ${p.id===selectedPatient ? P_COLORS[i%4] : 'var(--border)'}`,
            background: p.id===selectedPatient ? P_COLORS[i%4]+'18' : 'var(--card)',
            transition:'all .15s',
          }}>
            <div style={{
              width:32, height:32, borderRadius:'50%', display:'flex', alignItems:'center', justifyContent:'center',
              background: P_COLORS[i%4]+'22', color: P_COLORS[i%4], fontSize:13, fontWeight:700,
            }}>{p.name[0]}</div>
            <div style={{ textAlign:'left' }}>
              <div style={{ fontSize:13, fontWeight:600, color:'var(--text)' }}>{p.name}</div>
              <div style={{ fontSize:11, color:'var(--muted)' }}>{p.age} yrs · {p.location}</div>
            </div>
          </button>
        ))}
      </div>

      {/* 4 metric cards */}
      <div className="g4" style={{ marginBottom:14 }}>
        {[
          { label:'Heart Rate',   val:hr,       unit:'bpm', ok: hr>=60&&hr<=100,  icon:'❤️' },
          { label:'SpO2',         val:spo2,     unit:'%',   ok: spo2>=95,         icon:'🩸' },
          { label:'Inactive',     val:inactive, unit:'min', ok: inactive<=60,     icon:'⏱️' },
          { label:'Steps Today',  val:steps,    unit:'',    ok: steps>=500,       icon:'👟' },
        ].map(m => (
          <div className="metric" key={m.label}>
            <div className="metric-label">{m.icon} {m.label}</div>
            <div className="metric-val" style={{ color: m.ok ? 'var(--text)' : 'var(--red)' }}>
              {m.val}<span style={{ fontSize:14, color:'var(--muted)', fontWeight:400 }}> {m.unit}</span>
            </div>
            <div className="metric-sub">
              <span className={`badge ${m.ok ? 'b-green' : 'b-red'}`}>{m.ok ? '✓ Normal' : '⚠ Alert'}</span>
            </div>
          </div>
        ))}
      </div>

      <div className="g2" style={{ marginBottom:14 }}>
        {/* Risk gauge */}
        <div className="card">
          <div className="card-title">ML Risk Score — {patient?.name}</div>
          <div style={{ display:'flex', gap:22, alignItems:'center' }}>
            {/* SVG ring */}
            <svg width={100} height={100} style={{ flexShrink:0 }}>
              <circle cx={50} cy={50} r={40} fill="none" stroke="var(--border)" strokeWidth={8}/>
              <circle cx={50} cy={50} r={40} fill="none" stroke={riskColor}
                strokeWidth={8} strokeLinecap="round"
                strokeDasharray={`${2.51*riskScore} ${251-2.51*riskScore}`}
                transform="rotate(-90 50 50)"
                style={{ transition:'stroke-dasharray .7s ease' }}
              />
              <text x={50} y={47} textAnchor="middle" fill={riskColor} fontSize={18} fontWeight={700} fontFamily="JetBrains Mono">{riskScore}</text>
              <text x={50} y={60} textAnchor="middle" fill="#8b949e" fontSize={10}>/100</text>
            </svg>

            <div style={{ flex:1 }}>
              <div style={{ fontSize:14, fontWeight:600, color:riskColor, marginBottom:12 }}>{riskLabel}</div>
              {[
                { label:'Isolation Forest', pct: Math.round((live.anomaly_score||0.14)*100) },
                { label:'Random Forest',    pct: riskScore },
                { label:'Ensemble',         pct: Math.round(((live.anomaly_score||0.14)*60 + riskScore*0.4)) },
              ].map(r => (
                <div key={r.label} style={{ marginBottom:9 }}>
                  <div style={{ display:'flex', justifyContent:'space-between', fontSize:11, color:'var(--muted)', marginBottom:3 }}>
                    <span>{r.label}</span>
                    <span style={{ fontFamily:'var(--mono)' }}>{Math.min(r.pct,100)}%</span>
                  </div>
                  <div className="bar-wrap">
                    <div className="bar-fill" style={{ width:`${Math.min(r.pct,100)}%`, background:riskColor }} />
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Patient info */}
        <div className="card">
          <div className="card-title">Patient Info</div>
          {patient && (
            <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:14 }}>
              {[
                { l:'Name',        v: patient.name },
                { l:'Age',         v: `${patient.age} years` },
                { l:'Address',     v: patient.location || '—' },
                { l:'Family Member', v: patient.caregiver_name || '—' },
                { l:'Phone',       v: patient.caregiver_phone || '—' },
                { l:'Conditions',  v: patient.conditions || '—' },
              ].map(item => (
                <div key={item.l}>
                  <div style={{ fontSize:11, color:'var(--muted)', marginBottom:3 }}>{item.l}</div>
                  <div style={{ fontSize:13, fontWeight:500 }}>{item.v}</div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Charts */}
      <div className="g2">
        <div className="card">
          <div className="card-title">Heart Rate — Today</div>
          <ResponsiveContainer width="100%" height={155}>
            <LineChart data={hrData}>
              <CartesianGrid stroke="var(--border)" strokeDasharray="3 3"/>
              <XAxis dataKey="t" tick={{ fill:'var(--muted)', fontSize:10 }} interval={3}/>
              <YAxis domain={[50,120]} tick={{ fill:'var(--muted)', fontSize:10 }}/>
              <Tooltip contentStyle={{ background:'var(--card)', border:'1px solid var(--border)', borderRadius:8, fontSize:12 }}/>
              <Line type="monotone" dataKey="v" stroke="var(--red)" strokeWidth={2} dot={false} name="bpm"/>
            </LineChart>
          </ResponsiveContainer>
        </div>
        <div className="card">
          <div className="card-title">SpO2 — Today</div>
          <ResponsiveContainer width="100%" height={155}>
            <LineChart data={spo2Data}>
              <CartesianGrid stroke="var(--border)" strokeDasharray="3 3"/>
              <XAxis dataKey="t" tick={{ fill:'var(--muted)', fontSize:10 }} interval={3}/>
              <YAxis domain={[90,100]} tick={{ fill:'var(--muted)', fontSize:10 }}/>
              <Tooltip contentStyle={{ background:'var(--card)', border:'1px solid var(--border)', borderRadius:8, fontSize:12 }}/>
              <Line type="monotone" dataKey="v" stroke="var(--accent)" strokeWidth={2} dot={false} name="%"/>
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}