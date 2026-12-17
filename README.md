
# SecureLand Maharashtra

## Overview
SecureLand Maharashtra is an educational prototype for land-record integrity validation, digital forensics, evidence management, government workflow simulation, and fraud-risk screening.

**Developed by:** CyberBridge Digital Solutions, Pune

## Run on Windows

1. Open the project folder.
2. Install dependencies:

   `python -m pip install -r requirements.txt`

3. Start the application:

   `python -m streamlit run app.py`

4. Open `http://localhost:8501`.

## Security Configuration

The application requires strong passwords for configured roles.

For deployment, configure these environment variables:

- `SECURELAND_ADMIN_PASSWORD`
- `SECURELAND_TALATHI_PASSWORD`
- `SECURELAND_CITIZEN_PASSWORD`

Use unique passwords of at least 12 characters, including uppercase, lowercase, numbers and special characters.

Do not commit passwords, `.env` files, secrets, databases, evidence files or citizen uploads to GitHub.

## Main Features

- Land record management and search
- Evidence intake with SHA-256 hashing
- Integrity verification
- Chain of Custody
- Digital forensic tool integration
- Government workflow simulation
- Fraud-risk screening
- Reports and audit logs
- Role-based access control

## Render Deployment

Build Command:

`pip install -r requirements.txt`

Start Command:

`streamlit run app.py --server.address 0.0.0.0 --server.port $PORT`

Configure the three password environment variables in Render before starting the application.

For a temporary free demo, `SECURELAND_DATA_DIR=/tmp/secureland_data` may be configured. Render free filesystem storage is ephemeral. Data may be lost after restart or redeployment.

## Important Disclaimer

This is an educational innovation prototype and is not an official Government of Maharashtra system.

Do not upload real or confidential citizen, land-record or legal documents. Production use requires independent security testing, legal review, access-control validation and reliable persistent storage.

## Fraud Detection Limitations

The fraud detection engine uses explainable rule-based screening. Its results are indicative and are not a legally validated determination of fraud. It does not automatically reject land applications.
