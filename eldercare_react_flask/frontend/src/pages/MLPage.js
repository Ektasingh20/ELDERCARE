// src/pages/MLPage.js
import React, { useState, useEffect } from 'react';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
  RadarChart, Radar, PolarGrid, PolarAngleAxis, ResponsiveContainer,
} from 'recharts';

const MODELS = [
  {
    id:'iso', icon:'🌲', name:'Isolation Forest', sub:'Anomaly Detection', color:'#3fb950',
    desc:'Trained on 90 days of sensor data. It learns what "normal" looks like, then flags anything unusual — no labelled data needed.',
    why:'Useful because at first we have no labelled anomaly data. The model learns normal first.',
    stats:[{l:'Accuracy',v:'94.2%'},{l:'Precision',v:'91%'},{l:'Recall',v:'96%'},{l:'F1 Score',v:'0.93'}],
  },
  {
    id:'rf', icon:'🌳', name:'Random Forest', sub:'Risk Score (0–100)', color:'#58a6ff',
    desc:'An ensemble of 150 decision trees. Each tree gives a vote; majority wins. Combines 12 features to produce a 0–100 risk score.',
    why:'Ensemble reduces individual tree errors. Score above 70 automatically triggers a caregiver alert.',
    stats:[{l:'AUC-ROC',v:'0.87'},{l:'Trees',v:'150'},{l:'Features',v:'12'},{l:'Alert at',v:'>70'}],
  },
  {
    id:'lstm', icon:'🔗', name:'LSTM Network', sub:'Sequential Patterns', color:'#d29922',
    desc:'Learns 24-hour activity sequences for each patient. Flags when today\'s pattern is very different from their personal baseline.',
    why:'LSTM remembers past steps — important for time-series health data like daily routines.',
    stats:[{l:'Accuracy',v:'89%'},{l:'Avg Error',v:'±8 min'},{l:'Seq Len',v:'24 hrs'},{l:'Train',v:'30 days'}],
  },
];

const FEATURES = [
  { name:'Inactivity Duration',    val:0.95, color:'#f85149' },
  { name:'Routine Deviation',      val:0.82, color:'#d29922' },
  { name:'Sleep Wake Count',       val:0.78, color:'#bc8cff' },
  { name:'Step Count',             val:0.72, color:'#58a6ff' },
  { name:'Medication Timing',      val:0.65, color:'#3fb950' },
  { name:'Heart Rate Variability', val:0.58, color:'#3fb950' },
];

const RADAR_DATA = [
  {axis:'Movement', today:42, normal:80},
  {axis:'Sleep',    today:60, normal:75},
  {axis:'Meds',     today:100,normal:95},
  {axis:'Vitals',   today:70, normal:85},
  {axis:'Routine',  today:38, normal:80},
  {axis:'Social',   today:52, normal:65},
];

const LOSS_DATA = Array.from({length:10},(_,i)=>({
  e:`E${i+1}`,
  train: parseFloat((0.8-i*0.068+Math.random()*0.01).toFixed(3)),
  val:   parseFloat((0.85-i*0.062+Math.random()*0.015).toFixed(3)),
}));

function AnimBar({ val, color, delay }) {
  const [w, setW] = useState(0);
  useEffect(()=>{ const t=setTimeout(()=>setW(val*100),delay); return()=>clearTimeout(t); },[val,delay]);
  return (
    <div className="bar-wrap" style={{ height:7, marginTop:4 }}>
      <div className="bar-fill" style={{ width:`${w}%`, background:color, transition:'width .8s ease' }}/>
    </div>
  );
}

export default function MLPage() {
  const [active, setActive] = useState('iso');
  const m = MODELS.find(x=>x.id===active);

  return (
    <div>
      <div style={{ marginBottom:20 }}>
        <div style={{ fontSize:16, fontWeight:700 }}>🤖 ML Models</div>
        <div style={{ fontSize:13, color:'var(--muted)', marginTop:4 }}>
          Three models working together — anomaly detection, risk scoring, and pattern learning
        </div>
      </div>

      <div style={{ display:'grid', gridTemplateColumns:'250px 1fr', gap:18 }}>

        {/* Left: model list */}
        <div>
          {MODELS.map(model=>(
            <div key={model.id} className="card" onClick={()=>setActive(model.id)} style={{
              marginBottom:10, cursor:'pointer',
              border:`1px solid ${active===model.id ? model.color : 'var(--border)'}`,
              background: active===model.id ? model.color+'0d' : 'var(--card)',
              transition:'all .15s',
            }}>
              <div style={{ display:'flex', alignItems:'center', gap:10 }}>
                <span style={{ fontSize:22 }}>{model.icon}</span>
                <div>
                  <div style={{ fontSize:13, fontWeight:600, color: active===model.id ? model.color : 'var(--text)' }}>
                    {model.name}
                  </div>
                  <div style={{ fontSize:11, color:'var(--muted)' }}>{model.sub}</div>
                </div>
              </div>

              {active===model.id && (
                <div style={{ display:'flex', gap:7, flexWrap:'wrap', marginTop:12 }}>
                  {model.stats.map(s=>(
                    <div key={s.l} style={{
                      padding:'5px 10px', borderRadius:7, textAlign:'center',
                      background:model.color+'18', border:`1px solid ${model.color}30`,
                    }}>
                      <div style={{ fontFamily:'var(--mono)', fontSize:14, fontWeight:700, color:model.color }}>{s.v}</div>
                      <div style={{ fontSize:10, color:'var(--muted)', marginTop:2 }}>{s.l}</div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}

          {/* Pipeline */}
          <div className="card" style={{ marginTop:4 }}>
            <div style={{ fontSize:11, color:'var(--muted)', textTransform:'uppercase', letterSpacing:'.5px', marginBottom:12 }}>
              Data Pipeline
            </div>
            {[
              {k:'📡 Sensors', v:'PIR, Door, Bed, Dispenser'},
              {k:'⚙️ Process', v:'Clean → Scale → Encode'},
              {k:'🧠 Models',  v:'ISO → RF → LSTM'},
              {k:'🔔 Output',  v:'Risk Score + Alert'},
            ].map(row=>(
              <div key={row.k} style={{ display:'flex', justifyContent:'space-between', padding:'7px 0', borderBottom:'1px solid var(--border)', fontSize:12 }}>
                <span style={{ color:'var(--muted)' }}>{row.k}</span>
                <span style={{ color:'var(--text)', textAlign:'right' }}>{row.v}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Right: detail */}
        <div>
          {/* Selected model card */}
          <div className="card" style={{ marginBottom:14, border:`1px solid ${m.color}40`, background:`${m.color}08` }}>
            <div style={{ display:'flex', alignItems:'center', gap:12, marginBottom:12 }}>
              <span style={{ fontSize:28 }}>{m.icon}</span>
              <div>
                <div style={{ fontSize:16, fontWeight:700, color:m.color }}>{m.name}</div>
                <div style={{ fontSize:12, color:'var(--muted)' }}>{m.sub}</div>
              </div>
            </div>
            <p style={{ fontSize:13, lineHeight:1.75, marginBottom:10 }}>{m.desc}</p>
            <div style={{ padding:'9px 13px', borderLeft:`3px solid ${m.color}`, background:`${m.color}10`, borderRadius:'0 7px 7px 0', fontSize:13, color:'var(--muted)' }}>
              💡 <b style={{ color:'var(--text)' }}>Why this model?</b> {m.why}
            </div>
          </div>

          <div className="g2" style={{ marginBottom:14 }}>
            {/* Feature importance */}
            <div className="card">
              <div className="card-title">Feature Importance (Random Forest)</div>
              {FEATURES.map((f,i)=>(
                <div key={f.name} style={{ marginBottom:10 }}>
                  <div style={{ display:'flex', justifyContent:'space-between', fontSize:12, marginBottom:3 }}>
                    <span>{f.name}</span>
                    <span style={{ fontFamily:'var(--mono)', color:f.color }}>{f.val.toFixed(2)}</span>
                  </div>
                  <AnimBar val={f.val} color={f.color} delay={i*80}/>
                </div>
              ))}
            </div>

            {/* Radar */}
            <div className="card">
              <div className="card-title">Today vs Baseline Radar</div>
              <ResponsiveContainer width="100%" height={210}>
                <RadarChart data={RADAR_DATA}>
                  <PolarGrid stroke="var(--border)"/>
                  <PolarAngleAxis dataKey="axis" tick={{ fill:'var(--muted)', fontSize:11 }}/>
                  <Radar name="Normal" dataKey="normal" stroke="var(--green)" fill="var(--green)" fillOpacity={0.12} strokeWidth={1.5}/>
                  <Radar name="Today"  dataKey="today"  stroke="var(--red)"   fill="var(--red)"   fillOpacity={0.2}  strokeWidth={2}/>
                  <Tooltip contentStyle={{ background:'var(--card)', border:'1px solid var(--border)', borderRadius:8, fontSize:12 }}/>
                </RadarChart>
              </ResponsiveContainer>
              <div style={{ display:'flex', gap:16, justifyContent:'center', fontSize:12, marginTop:6 }}>
                <span style={{ color:'var(--green)' }}>● Normal</span>
                <span style={{ color:'var(--red)' }}>● Today</span>
              </div>
            </div>
          </div>

          {/* Training loss */}
          <div className="card">
            <div className="card-title">Training vs Validation Loss (LSTM)</div>
            <div style={{ fontSize:12, color:'var(--muted)', marginBottom:12 }}>
              Both lines going down = model is learning. Small gap = no overfitting.
            </div>
            <ResponsiveContainer width="100%" height={145}>
              <LineChart data={LOSS_DATA}>
                <CartesianGrid stroke="var(--border)" strokeDasharray="3 3"/>
                <XAxis dataKey="e" tick={{ fill:'var(--muted)', fontSize:11 }}/>
                <YAxis domain={[0,1]} tick={{ fill:'var(--muted)', fontSize:11 }}/>
                <Tooltip contentStyle={{ background:'var(--card)', border:'1px solid var(--border)', borderRadius:8, fontSize:12 }}/>
                <Line type="monotone" dataKey="train" stroke="var(--accent)" strokeWidth={2} dot={false} name="Train Loss"/>
                <Line type="monotone" dataKey="val"   stroke="var(--yellow)" strokeWidth={2} dot={false} strokeDasharray="4 2" name="Val Loss"/>
              </LineChart>
            </ResponsiveContainer>
            <div style={{ display:'flex', gap:18, justifyContent:'center', fontSize:12, marginTop:8 }}>
              <span style={{ color:'var(--accent)' }}>— Train Loss</span>
              <span style={{ color:'var(--yellow)' }}>- - Val Loss</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
