// src/pages/Dashboard.js
import React, { useState, useEffect } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

const P_COLORS = ['#58a6ff','#3fb950','#d29922','#bc8cff'];

function makeHR()   { return Array.from({length:18},(_,i)=>({ t:`${8+i}:00`, v: 65+Math.floor(Math.random()*28) })); }
function makeSpO2() { return Array.from({length:18},(_,i)=>({ t:`${8+i}:00`, v: parseFloat((95.5+Math.random()*3).toFixed(1)) })); }

export default function Dashboard({ patients, selectedPatient, setSelectedPatient, sensorData }) {
  const [hrData]   = useState(makeHR);
  const [spo2Data] = useState(makeSpO2);

  const live = (sensorData && sensorData[selectedPatient]) || {};
  const hr          = live.heart_rate    || 78;
  const spo2        = live.spo2          || 97.4;
  const inactive    = live.inactive_mins || 22;
  const steps       = live.steps         || 714;
  const riskScore   = live.risk_score    || 28;
  const riskColor   = riskScore >= 70 ? 'var(--red)' : riskScore >= 40 ? 'var(--yellow)' : 'var(--green)';
  const riskLabel   = riskScore >= 70 ? '🔴 High Risk' : riskScore >= 40 ? '🟡 Moderate' : '🟢 Low Risk';

  const patient = patients.find(p=>p.id===selectedPatient) || patients[0];

  return (
    <div>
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
