# SecureLand Government Workflow Upgrade (Prototype)

## काय जोडले आहे
- मूळ `app.py`, database, forensics, evidence आणि hash-ledger मॉड्यूल जतन.
- `governance.py`: administrative unit master, mutation applications, grievance register, workflow event history, document register, audit events.
- `secureland_v2.py`: Citizen, Talathi, Tahsildar आणि Admin login-आधारित नवीन workflow UI.
- जुन्या `secureland.db` मधील मूळ tables आणि records कायम ठेवले जातात; नवीन tables `init_governance()` द्वारे तयार होतात.

## Windows वर चालवणे
1. ZIP extract करा.
2. Command Prompt मध्ये project folder उघडा.
3. `python -m venv .venv`
4. `.venv\Scripts\activate`
5. `pip install -r requirements.txt`
6. खालील environment variables सेट करा (प्रत्येकासाठी स्वतंत्र strong password):
   - `SECURELAND_CITIZEN_PASSWORD`
   - `SECURELAND_TALATHI_PASSWORD`
   - `SECURELAND_TAHSILDAR_PASSWORD`
   - `SECURELAND_ADMIN_PASSWORD`
7. `streamlit run secureland_v2.py`

PowerShell उदाहरण:
```powershell
$env:SECURELAND_CITIZEN_PASSWORD="Use-A-Unique-Long-Password!"
$env:SECURELAND_TALATHI_PASSWORD="Use-A-Different-Long-Password!"
$env:SECURELAND_TAHSILDAR_PASSWORD="Use-Another-Long-Password!"
$env:SECURELAND_ADMIN_PASSWORD="Use-A-Fourth-Long-Password!"
streamlit run secureland_v2.py
```

## महत्त्वाच्या मर्यादा
हा संशोधन/Demo prototype आहे. अधिकृत 7/12/8A/property card data, government API, Aadhaar/eKYC, legal eSign, GIS cadastral boundaries, SMS/email gateway, departmental approval किंवा production certification यातून आपोआप उपलब्ध होत नाही. अधिकृत परवानगी व स्वतंत्र security/legal review आवश्यक आहे. खरे नागरिकांचे संवेदनशील तपशील demo मध्ये टाकू नका.

## सुरक्षित migration
- पहिल्या run आधी `secureland.db` आणि `evidence/` ची स्वतंत्र backup घ्या.
- जुन्या `app.py` ला बदललेले नाही; जुन्या UI साठी `streamlit run app.py`.
- नवीन workflow UI साठी `streamlit run secureland_v2.py`.
- `.streamlit/secrets.toml` मध्ये जुने credentials असतील तर ते GitHub वर commit करू नका; exposed समजून rotate करा.

## टप्पा 3 – Automated Testing आणि Quality Verification

प्रकल्पाच्या मुख्य फोल्डरमध्ये खालील कमांड चालवा:

```bash
python phase3_tests.py
```

ही चाचणी स्वतंत्र temporary SQLite database वापरते. त्यामुळे तुमच्या `secureland.db` मधील प्रत्यक्ष/demo माहिती बदलत नाही. चाचणी Land Record Integrity, Evidence SHA-256 व tampering detection, Chain of Custody, Blockchain Ledger chain, Mutation workflow, Grievance workflow, Document SHA-256 register, Dashboard/Audit, Python syntax आणि SQLite integrity तपासते.

निकाल `phase3_test_report.json` मध्ये तयार होतो. `PASS` म्हणजे या स्वयंचलित चाचण्यांतील तपासण्या यशस्वी झाल्या; याचा अर्थ सरकारी API, प्रत्यक्ष 7/12 पडताळणी, GIS, production security किंवा कायदेशीर मान्यता मिळाली असा होत नाही. ते स्वतंत्रपणे अधिकृत प्रवेश व प्रत्यक्ष परीक्षणाने सिद्ध करावे लागेल.
