# ElderCare AI — Flask + React Project
## GEC Ajmer | Semester 7 | 2024-25

---

## Folder Structure
```
ElderCare-FlaskReact/
├── backend/
│   ├── app.py                  ← Flask server (RUN THIS)
│   ├── email_config.json       ← Email setup
│   ├── requirements.txt
│   └── models/smote/           ← Trained ML models
│       ├── random_forest_smote.pkl
│       ├── scaler.pkl
│       └── metrics.json
└── frontend/
    ├── package.json
    ├── public/index.html
    └── src/
        ├── App.js + App.css
        ├── pages/              ← 5 pages
        ├── hooks/useSocket.js
        └── utils/api.js
```

---

## Chalane Ka Tarika

### CMD 1 — Backend:
```
cd C:\eldercare\eldercare\backend
pip install -r requirements.txt
python app.py
```

### CMD 2 — Frontend (naya CMD window):
```
cd C:\eldercare\eldercare\frontend
npm install
npm start
```

Browser mein khulega: http://localhost:3000

---

## Email Alert Setup (Optional)
`backend/email_config.json` kholo aur fill karo:
```json
{
  "enabled": true,
  "sender_email": "tumhara@gmail.com",
  "app_password": "xxxx xxxx xxxx xxxx"
}
```

App Password kaise banao:
1. myaccount.google.com → Security
2. 2-Step Verification ON karo
3. App Passwords → Generate karo

---

## ML Model Results (Week 5 & 6)
- Minority F1: 1.0 ✅
- Minority Recall: 1.0 ✅  
- Best Model: Random Forest + GridSearchCV
