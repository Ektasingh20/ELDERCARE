// src/pages/ActivityPage.js
import React, { useState, useEffect } from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import axios from 'axios';

const API = axios.create({ baseURL:'/api' });

function makeTimeline() {
  // Realistic hourly locations for an elderly person at home
  const schedule = [
    'bedroom','bedroom','bedroom','bedroom','bedroom','bedroom', // 0-5 sleeping
    'bedroom','bathroom','kitchen','living_room','living_room','kitchen', // 6-11
    'living_room','kitchen','living_room','garden','living_room','living_room', // 12-17
    'kitchen','living_room','living_room','bedroom','bedroom','bedroom', // 18-23
  ];
  return Array.from({length:24},(_,h)=>({
    hour: `${String(h).padStart(2,'0')}:00`,
    inactive: h<6 ? 55+Math.floor(Math.random()*10) : Math.floor(Math.random()*35+5),
    steps: h>=6&&h<=22 ? Math.floor(Math.random()*110+10) : 0,
    location: schedule[h],
  }));
}

const LOC_COLORS = { bedroom:'#58a6ff', living_room:'#3fb950', kitchen:'#d29922', bathroom:'#bc8cff', garden:'#3fb950' };

const DEMO_LOG = [
  { id:1, ts:'14:32', type:'movement',   loc:'Kitchen',     desc:'Movement detected — possibly cooking',     anomaly:false },
  { id:2, ts:'13:10', type:'medication', loc:'Bedroom',     desc:'Afternoon medication taken on time',       anomaly:false },
  { id:3, ts:'11:45', type:'inactivity', loc:'Bedroom',     desc:'No movement for 75 minutes',               anomaly:true  },
  { id:4, ts:'10:20', type:'movement',   loc:'Garden',      desc:'Morning walk activity detected',           anomaly:false },
  { id:5, ts:'09:00', type:'vitals',     loc:'Living Room', desc:'Heart rate 108 bpm — slightly elevated',   anomaly:true  },
  { id:6, ts:'07:30', type:'movement',   loc:'Kitchen',     desc:'Breakfast routine detected',               anomaly:false },
];

export default function ActivityPage({ patient }) {
  const [timeline] = useState(makeTimeline);
  const [log, setLog] = useState(DEMO_LOG);

  useEffect(() => {
    if (!patient) { setLog(DEMO_LOG); return; }
    API.get(`/activity/${patient.id}?limit=15`)
      .then(r => { if (r.data?.length) setLog(r.data); else setLog(DEMO_LOG); })
      .catch(()=> setLog(DEMO_LOG));
  }, [patient]);

  const totalSteps  = timeline.reduce((s,r)=>s+r.steps,0);
  const maxInactive = Math.max(...timeline.map(r=>r.inactive));
  const anomalies   = log.filter(l=>l.anomaly).length;
  const activeHrs   = timeline.filter(r=>r.steps>0).length;

  // location counts
  const locCount = timeline.reduce((acc,r)=>{ acc[r.location]=(acc[r.location]||0)+1; return acc; },{});

  return (
    <div>
      <div style={{ marginBottom:20 }}>
        <div style={{ fontSize:16, fontWeight:700 }}>🏃 Activity Log — {patient?.name || 'Patient'}</div>
        <div style={{ fontSize:13, color:'var(--muted)', marginTop:4 }}>24-hour movement and activity summary</div>
      </div>

      <div className="g4" style={{ marginBottom:14 }}>
        {[
          { l:'Total Steps',    v:totalSteps,  u:'',    ok:totalSteps>=500,    icon:'👟' },
          { l:'Max Inactive',   v:maxInactive, u:'min', ok:maxInactive<=60,    icon:'⏱️' },
          { l:'Anomalies',      v:anomalies,   u:'',    ok:anomalies===0,      icon:'⚠️' },
          { l:'Active Hours',   v:activeHrs,   u:'hrs', ok:activeHrs>=8,       icon:'✅' },
        ].map(m=>(
          <div className="metric" key={m.l}>
            <div className="metric-label">{m.icon} {m.l}</div>
            <div className="metric-val" style={{ color: m.ok?'var(--text)':'var(--red)' }}>
              {m.v}<span style={{ fontSize:14, color:'var(--muted)', fontWeight:400 }}> {m.u}</span>
            </div>
          </div>
        ))}
      </div>

      <div className="g2" style={{ marginBottom:14 }}>
        <div className="card">
          <div className="card-title">Inactivity per Hour</div>
          <ResponsiveContainer width="100%" height={175}>
            <BarChart data={timeline} barSize={7}>
              <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" vertical={false}/>
              <XAxis dataKey="hour" tick={{ fill:'var(--muted)', fontSize:9 }} interval={3}/>
              <YAxis tick={{ fill:'var(--muted)', fontSize:10 }}/>
              <Tooltip contentStyle={{ background:'var(--card)', border:'1px solid var(--border)', borderRadius:8, fontSize:12 }} formatter={v=>[`${v} min`,'Inactive']}/>
              <Bar dataKey="inactive" fill="var(--accent)" radius={[3,3,0,0]}/>
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="card">
          <div className="card-title">Time in Each Location</div>
          {Object.entries(locCount).sort((a,b)=>b[1]-a[1]).map(([loc,cnt])=>(
            <div key={loc} style={{ marginBottom:11 }}>
              <div style={{ display:'flex', justifyContent:'space-between', fontSize:12, marginBottom:4 }}>
                <span style={{ textTransform:'capitalize' }}>{loc.replace('_',' ')}</span>
                <span style={{ fontFamily:'var(--mono)', color: LOC_COLORS[loc]||'var(--muted)' }}>{cnt} hrs</span>
              </div>
              <div className="bar-wrap">
                <div className="bar-fill" style={{ width:`${(cnt/24)*100}%`, background: LOC_COLORS[loc]||'var(--muted)' }}/>
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="card">
        <div className="card-title">Recent Events</div>
        {log.map(e=>(
          <div key={e.id} style={{
            display:'flex', gap:14, alignItems:'flex-start',
            padding:'12px 0', borderBottom:'1px solid var(--border)',
          }}>
            <div style={{ width:8, height:8, borderRadius:'50%', marginTop:6, flexShrink:0, background: e.anomaly?'var(--red)':'var(--green)' }}/>
            <div style={{ flex:1 }}>
              <div style={{ display:'flex', justifyContent:'space-between', alignItems:'center', marginBottom:4 }}>
                <span style={{ fontSize:13, fontWeight:500, color:'var(--text)' }}>{e.desc}</span>
                <span className={`badge ${e.anomaly?'b-red':'b-green'}`}>{e.anomaly ? 'Anomaly' : 'Normal'}</span>
              </div>
              <div style={{ fontSize:11, color:'var(--muted)' }}>
                {e.loc} &nbsp;&middot;&nbsp; {e.ts}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
