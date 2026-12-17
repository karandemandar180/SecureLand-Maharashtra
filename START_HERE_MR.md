# SecureLand Advanced Edition — सुरुवात (Windows)

1. ZIP नवीन folder मध्ये Extract करा. जुना project overwrite करू नका.
2. Python 3.11+ install असल्याची खात्री करा.
3. त्या folder मध्ये Terminal / PowerShell उघडा.
4. खालील commands चालवा:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

5. चार स्वतंत्र मजबूत passwords फक्त current PowerShell session साठी सेट करा (उदाहरणातील values स्वतः बदला):

```powershell
$env:SECURELAND_ADMIN_PASSWORD = "Replace-With-Your-Own-Long-Password"
$env:SECURELAND_TALATHI_PASSWORD = "Replace-With-Your-Own-Long-Password"
$env:SECURELAND_TAHSILDAR_PASSWORD = "Replace-With-Your-Own-Long-Password"
$env:SECURELAND_CITIZEN_PASSWORD = "Replace-With-Your-Own-Long-Password"
```

6. Integrated prototype सुरू करा:

```powershell
streamlit run secureland_integrated.py
```

ब्राउझरमध्ये उघडलेला localhost पत्ता वापरा. ही demo login configuration आहे; production identity provider, hashed credential store, MFA, lockout/rate limiting आणि full service-layer RBAC अजून आवश्यक आहेत.

## सुरक्षा
- हा ZIP वितरित करण्यासाठी स्वच्छ केला आहे: कोणतेही SQLite database, पुरावे (evidence PDFs), secrets किंवा जुन्या backup copies समाविष्ट नाहीत.
- जुनी DB/evidence सामग्री तुमच्या मूळ सुरक्षित backup मधूनच वेगळ्या पद्धतीने restore करा; थेट production किंवा सार्वजनिक GitHub वर टाकू नका.
- फक्त synthetic/demo data वापरा. सरकारी API, वास्तविक 7/12, cadastral GIS, eSign किंवा SMS जोडलेले नाहीत.


## नवीन 5 Advanced Features (v3)
- Digital Mutation Notice: फेरफार नोटीस जारी करणे आणि हरकत नोंदवणे.
- Land Dispute Intelligence: वाद नोंदणी, प्राथमिक rule-based triage आणि प्रकरण यादी.
- Talathi Mobile Offline Sync API: डिव्हाइसकडून queued नोंदींचा batch स्वीकारणे. प्रत्यक्ष offline mobile UI वेगळे विकसित करावे लागेल.
- Government Integration Gateway: अधिकृत प्रणालींचे connector registry; कोणतेही सरकारी API प्रत्यक्ष जोडलेले नाही.
- Disaster & Encroachment Monitoring: क्षेत्रीय घटना, तीव्रता, ठिकाण आणि पुरावा संदर्भ नोंदवणे.

API docs: `http://127.0.0.1:8001/docs` येथे नवीन `Advanced State Features` विभाग पहा.
