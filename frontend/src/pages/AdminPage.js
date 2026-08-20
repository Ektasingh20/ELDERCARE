// src/pages/AdminPage.js
import React, { useState, useEffect } from 'react';
import axios from 'axios';

const API = axios.create({ baseURL:'/api' });

const SCENARIOS = [
  { id:'normal',     label:'😊 Normal Day',     color:'#3fb950', desc:'Sab theek — routine activities chal rahi hain' },
  { id:'inactivity', label:'🚨 No Movement',    color:'#f85149', desc:'3+ ghante se koi movement nahi — ALERT!' },
  { id:'sleep',      label:'😴 Sleep Problem',  color:'#d29922', desc:'Raat mein 5 baar uthna — disturbed sleep' },
  { id:'medication', label:'💊 Missed Medicine',color:'#bc8cff', desc:'Dawai lena bhool gaye — reminder alert' },
  { id:'fall',       label:'⚕️ Fall Risk',      color:'#f85149', desc:'Bathroom mein baar baar jaana — fall risk high' },
];

function makeSimData(scenario) {
  const base = { ts: new Date().toLocaleTimeString('en-IN') };
  switch(scenario){
    case 'normal':    return {...base, loc:'Living Room', inactive:18,  hr:74,  spo2:97.4, steps:62,  score:0.11, risk:18,  status:'NORMAL',       sc:'#3fb950', alert:null };
    case 'inactivity':return {...base, loc:'Bedroom',     inactive:195, hr:70,  spo2:96.8, steps:3,   score:0.91, risk:88,  status:'ANOMALY',       sc:'#f85149', alert:'🚨 No movement for 3+ hours! Caregiver ko SMS bheja gaya!' };
    case 'sleep':     return {...base, loc:'Bedroom',     inactive:8,   hr:82,  spo2:95.5, steps:22,  score:0.65, risk:62,  status:'WARNING',       sc:'#d29922', alert:'⚠️ 5 wake events detected! Normal threshold: 2' };
    case 'medication':return {...base, loc:'Living Room', inactive:35,  hr:77,  spo2:97.1, steps:38,  score:0.42, risk:48,  status:'WARNING',       sc:'#bc8cff', alert:'💊 Medicine not taken — 45 min overdue!' };
    case 'fall':      return {...base, loc:'Bathroom',    inactive:2,   hr:101, spo2:94.2, steps:14,  score:0.81, risk:85,  status:'HIGH RISK',     sc:'#f85149', alert:'⚕️ Bathroom visits: 4x normal at 2AM — Fall risk HIGH!' };
    default:          return base;
  }
}

export default function AdminPage({ patients, setPatients }) {
  const [tab, setTab]    = useState('add');
  const [form, setForm]  = useState({ name:'', age:'', location:'', caregiver_name:'', caregiver_phone:'', conditions:'' });
  const [msg, setMsg]    = useState('');
  const [simId, setSimId]= useState(null);
  const [simData, setSim]= useState(null);
  const [ivRef, setIvRef]= useState(null);

  const set = k => e => setForm(p=>({...p,[k]:e.target.value}));

  const handleAdd = async () => {
    if (!form.name||!form.age||!form.location){ setMsg('err:Name, Age and Address are required!'); setTimeout(()=>setMsg(''),3500); return; }
    try {
      const r = await API.post('/patients/add', {...form, age:parseInt(form.age)});
      setPatients(p=>[...p, r.data]);
      setMsg('ok:'+form.name+' added successfully!');
    } catch {
      const np = { id: Date.now(), ...form, age:parseInt(form.age) };
      setPatients(p=>[...p, np]);
      setMsg('ok:'+form.name+' added! (demo mode)');
    }
    setForm({ name:'', age:'', location:'', caregiver_name:'', caregiver_phone:'', conditions:'' });
    setTimeout(()=>setMsg(''),3500);
  };

  const startSim = id => {
    if (ivRef) clearInterval(ivRef);
    setSimId(id);
    setSim(makeSimData(id));
    const iv = setInterval(()=>setSim(makeSimData(id)), 2000);
    setIvRef(iv);
  };
  const stopSim = () => {
    if (ivRef) clearInterval(ivRef);
    setSimId(null); setSim(null); setIvRef(null);
  };
  useEffect(()=>()=>{ if(ivRef) clearInterval(ivRef); },[ivRef]);

  return (
    <div>
      <div style={{ marginBottom:20 }}>
        <div style={{ fontSize:16, fontWeight:700 }}>⚙️ Admin Panel</div>
        <div style={{ fontSize:13, color:'var(--muted)', marginTop:4 }}>Manage patients and monitor the system</div>
      </div>

      <div className="sub-tabs">
        {[{id:'add',label:'+ Add Patient'},{id:'list',label:'👥 Patients List'},{id:'sim',label:'🎮 Sensor Simulator'}].map(t=>(
          <button key={t.id} className={`sub-tab ${tab===t.id?'active':''}`} onClick={()=>setTab(t.id)}>{t.label}</button>
        ))}
      </div>

      {/* ADD PATIENT */}
      {tab==='add' && (
        <div style={{ maxWidth: 520 }}>
          <div className="card">
            <div className="card-title">New Patient Registration</div>

            {msg && (
              <div style={{
                padding:'10px 14px', borderRadius:8, marginBottom:14, fontSize:13, fontWeight:600,
                background: msg.startsWith('ok:') ? 'rgba(63,185,80,.1)' : 'rgba(248,81,73,.1)',
                border:`1px solid ${msg.startsWith('ok:') ? 'rgba(63,185,80,.3)' : 'rgba(248,81,73,.3)'}`,
                color: msg.startsWith('ok:') ? 'var(--green)' : 'var(--red)',
              }}>
                {msg.startsWith('ok:') ? '✅ ' : '❌ '}{msg.slice(3)}
              </div>
            )}

            <div style={{ display:'flex', flexDirection:'column', gap:12 }}>
              {[
                {k:'name',           l:'Patient Name *',         ph:'Suresh Kumar',          t:'text'},
                {k:'age',            l:'Age *',                  ph:'72',                    t:'number'},
                {k:'location',       l:'Home Address *',         ph:'12, MG Road, Jaipur',   t:'text'},
                {k:'caregiver_name', l:'Family Member Name',     ph:'Rahul Kumar (Son)',     t:'text'},
                {k:'caregiver_phone',l:'Family Member Phone',    ph:'+91-9876543210',        t:'text'},
                {k:'conditions',     l:'Medical Conditions',     ph:'Diabetes, High BP',     t:'text'},
              ].map(f=>(
                <div key={f.k}>
                  <label className="lbl">{f.l}</label>
                  <input className="inp" type={f.t} placeholder={f.ph} value={form[f.k]} onChange={set(f.k)}/>
                </div>
              ))}
              <button className="btn btn-p" style={{ marginTop:4, padding:'11px' }} onClick={handleAdd}>
                + Add Patient
              </button>
            </div>
          </div>


        </div>
      )}

      {/* PATIENTS LIST */}
      {tab==='list' && (
        <div className="card">
          <div className="card-title">Registered Patients ({patients.length})</div>
          <table className="tbl">
            <thead>
              <tr>
                <th>ID</th><th>Naam</th><th>Umar</th><th>Location</th><th>Caregiver</th><th>Conditions</th><th>Status</th>
              </tr>
            </thead>
            <tbody>
              {patients.map((p,i)=>(
                <tr key={p.id}>
                  <td style={{ fontFamily:'var(--mono)', color:'var(--muted)', fontSize:12 }}>#{p.id}</td>
                  <td>
                    <div style={{ display:'flex', alignItems:'center', gap:8 }}>
                      <div style={{ width:28, height:28, borderRadius:'50%', background:['rgba(88,166,255,.15)','rgba(63,185,80,.15)','rgba(210,153,34,.15)','rgba(188,140,255,.15)'][i%4], color:['#58a6ff','#3fb950','#d29922','#bc8cff'][i%4], display:'flex', alignItems:'center', justifyContent:'center', fontSize:12, fontWeight:700 }}>{p.name?.[0]}</div>
                      <span style={{ fontWeight:600 }}>{p.name}</span>
                    </div>
                  </td>
                  <td>{p.age} yrs</td>
                  <td style={{ fontSize:12, color:'var(--muted)' }}>{p.location||'—'}</td>
                  <td style={{ fontSize:12, color:'var(--muted)' }}>{p.caregiver_name||'—'}</td>
                  <td style={{ fontSize:12, color:'var(--muted)' }}>{p.conditions||'—'}</td>
                  <td>
                    <span className={`badge ${i===0?'b-red':'b-green'}`}>{i===0?'⚠ Alert':'✓ Normal'}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* SENSOR SIMULATOR */}
      {tab==='sim' && (
        <div>


          <div className="g3" style={{ marginBottom:18 }}>
            {SCENARIOS.map(s=>(
              <button key={s.id} onClick={()=>simId===s.id?stopSim():startSim(s.id)} style={{
                padding:'16px', borderRadius:10, cursor:'pointer', textAlign:'left',
                border:`2px solid ${simId===s.id ? s.color : 'var(--border)'}`,
                background: simId===s.id ? s.color+'1a' : 'var(--card)',
                transition:'all .15s', fontFamily:'Inter, sans-serif',
              }}>
                <div style={{ fontSize:20, marginBottom:6 }}>{s.label.split(' ')[0]}</div>
                <div style={{ fontSize:13, fontWeight:600, color: simId===s.id ? s.color : 'var(--text)', marginBottom:4 }}>
                  {s.label.slice(s.label.indexOf(' ')+1)}
                </div>
                <div style={{ fontSize:11, color:'var(--muted)', lineHeight:1.5 }}>{s.desc}</div>
                {simId===s.id && <div style={{ marginTop:8, fontSize:11, color:s.color, fontFamily:'var(--mono)', fontWeight:700 }}>● LIVE — click to stop</div>}
              </button>
            ))}
          </div>

          {simData && (
            <div className="g2">
              {/* Live sensor data */}
              <div className="card">
                <div style={{ display:'flex', alignItems:'center', gap:8, marginBottom:14 }}>
                  <div style={{ width:8, height:8, borderRadius:'50%', background:simData.sc, animation:'pulse 1s infinite' }}/>
                  <span style={{ fontFamily:'var(--mono)', fontSize:12, color:'var(--muted)' }}>LIVE — {simData.ts}</span>
                </div>
                <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:10, marginBottom:14 }}>
                  {[
                    {l:'📍 Location',   v:simData.loc,                  c:'var(--accent)'},
                    {l:'⏱ Inactive',    v:simData.inactive+' min',       c:simData.inactive>90?'var(--red)':'var(--green)'},
                    {l:'❤️ Heart Rate', v:simData.hr+' bpm',             c:'var(--yellow)'},
                    {l:'🩸 SpO2',       v:simData.spo2+'%',              c:'var(--green)'},
                    {l:'👟 Steps',      v:simData.steps,                  c:'var(--purple)'},
                    {l:'🧠 ML Score',   v:Math.round(simData.score*100)+'%', c:simData.score>0.65?'var(--red)':'var(--green)'},
                  ].map(d=>(
                    <div key={d.l} style={{ padding:'10px 12px', background:'var(--bg)', borderRadius:8, border:'1px solid var(--border)' }}>
                      <div style={{ fontSize:11, color:'var(--muted)' }}>{d.l}</div>
                      <div style={{ fontFamily:'var(--mono)', fontSize:16, fontWeight:700, color:d.c, marginTop:3 }}>{d.v}</div>
                    </div>
                  ))}
                </div>
                <div style={{ padding:'11px 14px', borderRadius:8, background:simData.sc+'15', border:`1px solid ${simData.sc}44` }}>
                  <div style={{ fontSize:13, fontWeight:700, color:simData.sc }}>Status: {simData.status}</div>
                  <div style={{ fontSize:12, color:'var(--muted)', marginTop:3 }}>Risk Score: {simData.risk}/100</div>
                </div>
              </div>

              {/* ML response */}
              <div className="card">
                <div className="card-title">ML Model Response</div>
                {[
                  {l:'Isolation Forest', v:simData.score*100,                     c:simData.score>0.65?'var(--red)':'var(--green)'},
                  {l:'Risk Score',       v:simData.risk,                           c:simData.risk>70?'var(--red)':'var(--green)'},
                  {l:'Ensemble',         v:simData.score*60+simData.risk*0.4,      c:'var(--purple)'},
                ].map(row=>(
                  <div key={row.l} style={{ marginBottom:14 }}>
                    <div style={{ display:'flex', justifyContent:'space-between', fontSize:12, color:'var(--muted)', marginBottom:4 }}>
                      <span>{row.l}</span>
                      <span style={{ fontFamily:'var(--mono)', color:row.c }}>{Math.min(Math.round(row.v),100)}%</span>
                    </div>
                    <div className="bar-wrap">
                      <div className="bar-fill" style={{ width:`${Math.min(row.v,100)}%`, background:row.c, transition:'width .5s ease' }}/>
                    </div>
                  </div>
                ))}

                {simData.alert ? (
                  <div style={{ padding:'12px 14px', borderRadius:8, background:'rgba(248,81,73,.1)', border:'1px solid rgba(248,81,73,.3)', marginTop:8 }}>
                    <div style={{ fontSize:13, fontWeight:700, color:'var(--red)', marginBottom:6 }}>ALERT TRIGGERED!</div>
                    <div style={{ fontSize:12, color:'var(--muted)', lineHeight:1.6 }}>{simData.alert}</div>
                    <div style={{ marginTop:10, fontSize:11, color:'var(--muted)', fontFamily:'var(--mono)' }}>
                      📱 SMS sent to caregiver<br/>
                      🔔 Push notification sent<br/>
                      📋 Logged in alert history
                    </div>
                  </div>
                ) : (
                  <div style={{ padding:'12px 14px', borderRadius:8, background:'rgba(63,185,80,.1)', border:'1px solid rgba(63,185,80,.25)', marginTop:8 }}>
                    <div style={{ fontSize:13, fontWeight:700, color:'var(--green)' }}>✅ Sab Normal Hai</div>
                    <div style={{ fontSize:12, color:'var(--muted)', marginTop:3 }}>Koi alert nahi — patient safe hai</div>
                  </div>
                )}
              </div>
            </div>
          )}

          {!simData && (
            <div style={{ textAlign:'center', padding:40, color:'var(--muted)', fontSize:14 }}>
              👆 Upar koi bhi scenario click karo — live sensor data simulate hoga!
            </div>
          )}
        </div>
      )}
    </div>
  );
}
