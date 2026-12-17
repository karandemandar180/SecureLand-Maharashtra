# Windows वर SecureLand Advanced Edition सुरू करा

1. ZIP नवीन folder मध्ये extract करा. जुना project overwrite करू नका.
2. त्या folder मध्ये PowerShell उघडा.
3. Virtual environment तयार करा आणि activate करा:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements_upgrade.txt
```

4. प्रत्येक भूमिकेसाठी वेगळा मजबूत password या PowerShell session मध्ये सेट करा (खालील नमुने स्वतःच्या unique passwords ने बदला):

```powershell
$env:SECURELAND_CITIZEN_PASSWORD="Replace-With-Unique-Strong-Password-1!"
$env:SECURELAND_TALATHI_PASSWORD="Replace-With-Unique-Strong-Password-2!"
$env:SECURELAND_TAHSILDAR_PASSWORD="Replace-With-Unique-Strong-Password-3!"
$env:SECURELAND_ADMIN_PASSWORD="Replace-With-Unique-Strong-Password-4!"
```

5. Integrated prototype चालवा:

```powershell
streamlit run secureland_integrated.py
```

जुना UI हवा असल्यासच `streamlit run app.py` वापरा. जुन्या UI मध्ये Tahsildar role उपलब्ध नाही.

## आधीच्या डेटाचे संरक्षण
पहिल्या run आधी `secureland.db` आणि `evidence` folder ची स्वतंत्र copy घ्या. या ZIP मध्ये database/evidence जतन केले आहेत. ZIP मधील जुने passwords वापरू नका; जुने secrets rotate करा. Passwords GitHub मध्ये commit करू नका.
