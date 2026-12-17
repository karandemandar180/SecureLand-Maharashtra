# SecureLand – Centralized Report Management (58 Templates)

## वापर
जुन्या SecureLand Streamlit app मधील **Reports & Audit Management** tab मध्ये Centralized Report Management जोडले आहे.

- 58 report templates / मराठी-इंग्रजी शीर्षके
- उपलब्ध local SQLite tables वरून read-only report generation
- Date range आणि keyword filter (source table मध्ये date column असल्यास date filter लागू)
- CSV (UTF-8 BOM), Excel (metadata + data sheets), PDF export
- Report ID, generated timestamp, generated-by आणि source table metadata
- Generated report साठी legacy audit log entry

## चालवणे (Windows)
1. ZIP Extract करा.
2. जुन्या प्रकल्पाच्या virtual environment मध्ये `pip install -r requirements.txt` चालवा.
3. आधीपासूनच्या सुरक्षित secrets/environment configuration वापरा. ZIP मध्ये कोणतेही production passwords ठेवलेले नाहीत.
4. `streamlit run app.py` चालवा.
5. Login झाल्यावर **Reports & Audit** tab उघडा.

## महत्त्वाच्या मर्यादा
- 58 ही report catalogue/template संख्या आहे. प्रत्येक अहवालाला लागणारा स्वतंत्र authoritative dataset उपलब्ध असेलच असे नाही. Missing source table असल्यास report रिकामा दिसेल; fabricated data तयार होत नाही.
- सध्याचे reports जुन्या prototype SQLite schema मधील उपलब्ध tables वापरतात. Mutation, GIS, notifications इत्यादींचे reports संबंधित module/data जोडल्यावर भरतील.
- Citizen data ownership filtering आणि jurisdiction-level row filtering production deployment आधी पूर्ण करणे आवश्यक आहे.
- PDF मध्ये Devanagari rendering साठी योग्य Unicode font configure करणे आवश्यक; CSV/Excel UTF-8 Unicode डेटा समर्थित करतात.
- हे prototype आहे; अधिकृत सरकारी नोंद/उतारा किंवा प्रमाणित forensic opinion नाही.
