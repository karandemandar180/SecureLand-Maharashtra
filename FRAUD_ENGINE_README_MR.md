# SecureLand Fraud Prevention & Detection Engine (V4)

## काय जोडले आहे?
- Pre-submission prevention screening: `/api/v1/fraud/prevention-check`
- Persisted fraud-risk assessment: `/api/v1/fraud/assessments`
- Filterable assessment register: `GET /api/v1/fraud/assessments`
- Fraud dashboard summary: `GET /api/v1/fraud/dashboard`
- Officer review workflow: `POST /api/v1/fraud/assessments/{assessment_id}/review`
- Streamlit dashboard मध्ये Fraud Prevention & Detection tab
- Audit event आणि tamper-evident prototype ledger entry

## तपासले जाणारे नियम (Explainable Rules)
1. गाव + सर्वे क्रमांकासाठी संभाव्य duplicate parcel reference.
2. एका जमीन नोंदीवर 30 दिवसांत 3 किंवा अधिक mutation applications.
3. अर्जदार आणि नोंदधारक नावातील mismatch.
4. अधिकृत source verification अपूर्ण.
5. मूळ रेकॉर्डशी mismatch नोंदवलेला.
6. SHA-256 document fingerprint वेगळ्या land record साठी पुन्हा वापरला जाणे.
7. वर्णनात बनावट/फसवणूक/दुबार/छेडछाडसारखे suspicious शब्द.

## Risk bands
- 0–24: Low
- 25–49: Medium
- 50–74: High
- 75–100: Critical

हे नियम-आधारित प्राथमिक triage आहेत. हा trained/validated ML model नाही. Score म्हणजे fraud probability नाही. Risk flag हा फसवणुकीचा पुरावा नाही. कोणताही अर्ज आपोआप नाकारला जात नाही; अधिकृत अधिकारी पुरावे व लागू कायदे तपासून निर्णय घेतात.

## API वापर
Run API:
```bash
uvicorn state_innovation.api:app --host 127.0.0.1 --port 8001
```
OpenAPI: `http://127.0.0.1:8001/docs`

Example screening request:
```json
{
  "village": "Demo Village",
  "survey_no": "123/1",
  "applicant": "Applicant Name",
  "recorded_holder": "Recorded Holder",
  "details": "Mutation request",
  "source_verified": false,
  "original_record_match": null,
  "document_sha256": null
}
```
Use headers `X-Actor` and `X-Role` only in local prototype. They are NOT secure authentication. Do not expose this prototype publicly. Production requires authenticated identity, MFA, jurisdiction-level authorization, rate limiting, encrypted/immutable evidence storage, security review and legal approval.

## Accuracy / validation
No accuracy percentage is claimed. Before operational use, create a representative, legally approved, anonymized and independently labelled dataset; split train/validation/test by case and time; measure precision, recall, F1, false-positive rate, false-negative rate, calibration and subgroup performance. Set thresholds with domain experts. A human reviewer must remain in the loop.
