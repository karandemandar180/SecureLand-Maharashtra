# SecureLand State Innovation Edition – Developer Preview

हे package विद्यमान SecureLand prototype च्या बाजूला स्वतंत्र `state_innovation/` module म्हणून जोडले आहे. जुना `app.py`, `database.py` किंवा `secureland.db` overwrite केलेले नाहीत.

## चालवणे
1. Python virtual environment सक्रिय करा.
2. `pip install -r state_innovation/requirements.txt`
3. `uvicorn state_innovation.api:app --host 127.0.0.1 --port 8001`
4. API docs: `http://127.0.0.1:8001/docs`

Development demo साठी API मध्ये `X-Actor` आणि `X-Role` headers वापरले जातात. **हे production authentication नाही.** Public internet वर expose करू नका. Production आधी OIDC/JWT, MFA, TLS, rate limits, secrets manager, jurisdiction-scoped authorization, encrypted evidence storage, PostgreSQL/PostGIS migration, independent security audit आवश्यक आहेत.

## Demo roles
`Citizen`, `Talathi`, `Tahsildar`, `DistrictAdmin`, `StateAdmin`, `ForensicOfficer`, `Auditor`.

## मुख्य APIs
- `GET /health`, `GET /api/v1/modules`
- `POST/GET /api/v1/land-records`
- `POST /api/v1/mutations`
- `GET /api/v1/intelligence/risk-alerts`
- `POST /api/v1/forensics/evidence`, `POST /api/v1/forensics/verify-hash/{id}`
- `GET /api/v1/geo/parcels`, `POST /api/v1/geo/observations`
- `POST /api/v1/citizen/requests`, `POST /api/v1/grievances`
- `GET /api/v1/governance/summary`, `GET /api/v1/ledger/verify`

## महत्त्वाच्या मर्यादा
- SQLite हा local prototype database आहे; राज्यस्तरीय deployment साठी PostgreSQL + PostGIS वापरा.
- GIS boundaries साठी अधिकृत cadastral data आवश्यक. Demo coordinates कायदेशीर सीमा नाहीत.
- Risk scores हे फक्त human-review साठी संकेत आहेत; स्वयंचलित मालकी/फेरफार निर्णय नाहीत.
- Hash-chain ledger हा tamper-evident prototype आहे; decentralized blockchain किंवा कायदेशीर प्रमाणपत्र नाही.
- सरकारी APIs/डेटा जोडलेले नाहीत. अधिकृत परवानगी व credentials मिळाल्यावर adapters जोडावेत.

## Streamlit dashboard (optional)
`streamlit run state_innovation/dashboard.py` — यासाठी मुख्य project environment मध्ये Streamlit install असणे आवश्यक आहे. Dashboard विद्यमान DB मधील नोंदी वाचतो; demo role selector हा authentication नाही.


## v0.2 Advanced State Features
- `POST/GET /api/v1/mutation-notices`, `POST /api/v1/mutation-notices/{id}/objections`, `GET /api/v1/mutation-notices/{id}/objections`
- `POST /api/v1/disputes`, `GET /api/v1/disputes/intelligence`
- `POST /api/v1/mobile/sync`, `GET /api/v1/mobile/sync-queue`
- `POST/GET /api/v1/integrations/connectors`
- `POST/GET /api/v1/field-incidents`

या APIs साठी नवीन SQLite tables तयार होतात. Mutation notices सध्या in-app नोंद आहेत; SMS/email/postal delivery जोडलेले नाही. Mobile endpoint sync receipt स्वीकारतो; native Android offline app नाही. Integration Gateway फक्त connector नोंदणी करतो; सरकारी endpoints/credentials जोडलेले नाहीत. Dispute triage rule-based असून अंतिम निर्णय अधिकृत अधिकाऱ्याचाच राहतो.
