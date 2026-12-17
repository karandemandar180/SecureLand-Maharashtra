# SecureLand Maharashtra – Integrated Prototype (37-module catalogue)

## चालू करण्याची पद्धत

1. ZIP Extract करा आणि `SecureLand_Stable_Project` फोल्डर उघडा.
2. Python 3.10+ आणि आवश्यक packages install करा:

```bash
pip install -r requirements.txt
```

3. प्रत्येक role साठी स्वतंत्र मजबूत environment password सेट करा:

```bash
# Windows PowerShell example (current terminal session)
$env:SECURELAND_CITIZEN_PASSWORD="Use-A-Strong-Unique-Password"
$env:SECURELAND_TALATHI_PASSWORD="Use-A-Strong-Unique-Password"
$env:SECURELAND_TAHSILDAR_PASSWORD="Use-A-Strong-Unique-Password"
$env:SECURELAND_ADMIN_PASSWORD="Use-A-Strong-Unique-Password"
```

4. Integrated dashboard सुरू करा:

```bash
streamlit run secureland_integrated.py
```

जुना dashboard हवा असल्यास `streamlit run app.py` किंवा आधीचा expanded dashboard हवा असल्यास `streamlit run secureland_v2.py` वापरा.

## चाचण्या

```bash
python phase3_tests.py
python test_integrated_extensions.py
```

दोन्ही test suites temporary SQLite database वापरतात. मुख्य `secureland.db` test दरम्यान बदलत नाही.

## 37-module catalogue बद्दल स्पष्टता

27 पूर्वीच्या modules/features आणि 10 पुढील विकासासाठी ओळखलेल्या modules यांना एकत्र दाखवले आहे. सर्व 37 modules production-ready नाहीत. या integrated prototype मध्ये land/mutation/grievance/document workflows, local digital evidence and custody, SHA-256 checks, local hash-linked ledger, rule-based risk flags, GIS coordinate register, audit, backup, notification queue आणि integration placeholders उपलब्ध आहेत.

खालील गोष्टींसाठी बाह्य अधिकृत प्रवेश/प्रमाणपत्र/स्वतंत्र विकास आवश्यक आहे: MahaBhulekh किंवा इतर सरकारी API, अधिकृत 7/12/8A/property-card data, cadastral GIS boundaries, legally valid eSign, SMS/email delivery provider, TOTP MFA, PostgreSQL migration, production-grade disaster recovery आणि validated ML fraud model. eSign आणि notification tabs सध्या queue/placeholder आहेत; प्रत्यक्ष signature किंवा SMS/email पाठवत नाहीत.

## सुरक्षा सूचना

- हा research/demo prototype आहे; अधिकृत महाराष्ट्र शासन प्रणाली नाही.
- खरे Aadhaar, बँक, वैयक्तिक किंवा गोपनीय जमीन/न्यायालयीन पुरावे वापरू नका.
- GitHub वर secrets, passwords किंवा वास्तविक evidence/database commit करू नका.
- Production पूर्वी independent security audit, encryption, MFA, session expiry, access-control review, backup restore drill, legal approvals आणि authorized API credentials आवश्यक आहेत.
- AI risk scoring सध्या explainable rule-based triage आहे; तो मालकी ठरवत नाही किंवा फेरफार मंजूर/नामंजूर करत नाही.
- स्थान निर्देशांक हे manually entered demo points आहेत; ते survey-certified boundaries नाहीत.


## State Edition Architecture
संपूर्ण state-level architecture, module-wise waves आणि production dependencies साठी `STATE_ARCHITECTURE_MR.md` पहा. चार roles साठी `auth_security.py` मध्ये Tahsildar role जोडला आहे. `access_control.py` ही permission policy starter आहे; UI आणि प्रत्येक service/database operation मध्ये enforcement करणे पुढील आवश्यक काम आहे.
