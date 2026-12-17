# SecureLand – Government Workflow Update (V4 add-on)

## काय जोडले आहे
- Collector, Additional Collector, SDO, Tahsildar, Naib Tahsildar, Circle Officer यांच्यासह 10 role labels.
- उपलब्ध strong passwords वर आधारित role selection; जुन्या Admin/Talathi/Citizen secrets कायम.
- स्वतंत्र Government Workflow tab: अर्ज नोंदणी, role queue, forward, return, decision note, close, event history.
- SQLite मधील `gov_cases` आणि `gov_case_events` tables.
- Senior officer monitoring view; Collector प्रत्येक फेरफाराचा अनिवार्य मंजूरकर्ता नाही.
- Auditor read-only workflow access.

## नवीन role passwords configure करणे
`.streamlit/secrets.toml` मध्ये प्रत्येक नवीन role साठी स्वतंत्र, मजबूत आणि वेगळा password जोडा. Passwords कधीही screenshot किंवा chat मध्ये पाठवू नका.

```toml
SECURELAND_ADMIN_PASSWORD = "<existing-admin-password>"
SECURELAND_TALATHI_PASSWORD = "<existing-talathi-password>"
SECURELAND_CITIZEN_PASSWORD = "<existing-citizen-password>"
SECURELAND_COLLECTOR_PASSWORD = "<new-unique-strong-password>"
SECURELAND_ADDITIONAL_COLLECTOR_PASSWORD = "<new-unique-strong-password>"
SECURELAND_SDO_PASSWORD = "<new-unique-strong-password>"
SECURELAND_TAHSILDAR_PASSWORD = "<new-unique-strong-password>"
SECURELAND_NAIB_TAHSILDAR_PASSWORD = "<new-unique-strong-password>"
SECURELAND_CIRCLE_OFFICER_PASSWORD = "<new-unique-strong-password>"
SECURELAND_AUDITOR_PASSWORD = "<new-unique-strong-password>"
```

Minimum 12 characters, uppercase, lowercase, number आणि special character आवश्यक. फक्त configure केलेले roles login dropdown मध्ये दिसतील. Admin/Talathi/Citizen हे baseline roles आवश्यक आहेत.

## Run
```cmd
python -m streamlit run app.py
```

## Demo flow
Citizen → Talathi → Circle Officer → Tahsildar → SDO → Collector.
Forward target निवडता येतो; Naib Tahsildar आणि Additional Collector कडेही configurable routing करता येते. प्रत्यक्ष महसूल कायदा/स्थानिक शासन आदेशानुसार routing आणि निर्णय-अधिकार निश्चित करणे आवश्यक आहे.

## महत्त्वाच्या मर्यादा
- हा demonstration prototype आहे; अधिकृत सरकारी प्रणाली नाही.
- सध्या role-level shared passwords आहेत, individual staff accounts नाहीत.
- District/Taluka/Village fields नोंदवले जातात; प्रत्यक्ष user-to-jurisdiction binding व कठोर jurisdiction isolation पुढील production काम आहे.
- Citizen demo role मध्ये अर्ज role-level वर दिसतात; वैयक्तिक नागरिक खात्यांची isolation अजून जोडायची आहे.
- Workflow routing हे configurable demo path आहे; प्रत्येक mutation Collector पर्यंत पाठवणे आवश्यक नाही.
- Real land record APIs, official mutation integrations, eSign, SMS, certified GIS आणि production hosting जोडलेले नाहीत.
- Synthetic data वापरा; confidential citizen/land data upload करू नका.
