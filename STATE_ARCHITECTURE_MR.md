# SecureLand Advanced Edition — Maharashtra State Architecture

## 1. Scope
State-level prototype covering Land Governance, AI-assisted risk triage, Digital Forensics, GIS, blockchain-style hash ledger, citizen services, cybersecurity, field mobility and analytics. This is not an official Government of Maharashtra service and does not certify title/ownership.

## 2. Logical architecture

```text
Citizen Web / Mobile PWA     Talathi Field PWA     Officer/Admin Portal
          \                    |                    /
           ---- Identity + MFA + RBAC Gateway -----
                           |
                    Application Services
  Land Register | Mutation Workflow | Grievances | Document Register
  Evidence Intake | Chain of Custody | GIS Parcel Adapter | Notifications
  AI Risk Triage | Ledger Verification | Reports | Audit & Monitoring
                           |
                  Data & Integration Layer
  PostgreSQL (target) | Object Storage | Append-only Audit | Backup Vault
  GIS/PostGIS | Hash Ledger | API Adapters (authorized only)
                           |
       Authorized MahaBhulekh / Registration / eSign / SMS integrations
```

## 3. Administrative hierarchy
Maharashtra → Division → District → Taluka → Circle/Sajja → Village → Survey/Gat/Parcel. Every record and action should carry a jurisdiction scope. Demo GIS coordinates must never be treated as cadastral boundaries.

## 4. Module-wise implementation waves

| Wave | Modules | Acceptance criteria |
|---|---|---|
| A — Foundation | Four-role login, RBAC, session controls, password hashing, audit, backup/restore | Role tests pass; no default passwords; backup restore verified |
| B — Land governance | Land register, mutation, notices, objections, appeals, grievances, SLA, document register | End-to-end workflow with jurisdiction restrictions |
| C — Forensics & security | Evidence intake, SHA-256, custody events, verification, tool-result register, incident log | Hash mismatch detected; custody history traceable |
| D — AI | OCR queue, Marathi/English extraction review, rule-based risk triage, anomaly alerts, explainability | Human review required; no automated ownership/approval decisions |
| E — GIS & mobile | Parcel/GIS adapter, field survey capture, offline queue, sync conflict log, QR verification | Coordinate validation; offline/online sync tests |
| F — Ledger & analytics | Hash-chained event ledger, verification, district/taluka dashboards, exports | Tamper-evident chain test; aggregate metrics reconciled |
| G — State integration | API gateway, consent/authorization, eSign/SMS adapters, monitoring, DR | Written API authorization, security assessment, load and DR tests |

## 5. Role model
- Citizen: own submissions, grievance and application tracking only.
- Talathi: village-scoped draft entry, field survey, initial review and evidence intake.
- Tahsildar: taluka-scoped review, permitted decisions, grievance escalation and ledger verification.
- Admin: configuration, user provisioning, security/audit administration. Administrative privilege must not silently alter land ownership.

## 6. Data protection and forensic controls
- Use synthetic data during development; do not upload Aadhaar, bank data or real confidential case evidence to the demo.
- Keep evidence originals immutable; store SHA-256, acquisition time, actor, case reference and custody events.
- Separate evidence files from the application database; encrypt storage and backups.
- Add MFA, rate limiting, secure cookies, CSRF protections, secrets management, least privilege and monitored admin actions before production.
- Blockchain-style hash chaining is tamper-evidence, not a substitute for trusted signatures, access controls or legal admissibility.

## 7. Production dependencies / not yet live
Official land-record APIs, cadastral GIS layers, registration data, eSign, SMS/email, identity verification, satellite imagery, PostgreSQL/PostGIS, object storage, TOTP MFA and state hosting require approved providers, credentials, data-sharing agreements, legal review and security certification.

## 8. Current code baseline and next work
The current integrated Streamlit prototype already contains land register, mutation, grievances, document register, evidence/custody, GIS point capture, hash ledger, rule-based risk triage, integration placeholders, backup utility and module catalogue. The original auth helper had only three roles; this iteration adds Tahsildar to its allowed-role list and provides a central permission policy starter. The dashboard still needs permission checks wired into every action and the role-based hierarchy enforced at the service/database layer.
