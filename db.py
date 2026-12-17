from __future__ import annotations
import os, sqlite3
from pathlib import Path

BASE = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv('SECURELAND_STATE_DB', str(BASE / 'secureland_state.db')))
SCHEMA = '''
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, username TEXT UNIQUE NOT NULL, role TEXT NOT NULL, unit_id TEXT, active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS geo_admin_units(id TEXT PRIMARY KEY, parent_id TEXT REFERENCES geo_admin_units(id), level TEXT NOT NULL, name TEXT NOT NULL, code TEXT UNIQUE);
CREATE TABLE IF NOT EXISTS land_records(id TEXT PRIMARY KEY, unit_id TEXT REFERENCES geo_admin_units(id), village TEXT NOT NULL, survey_no TEXT NOT NULL, holder_name TEXT, record_type TEXT NOT NULL DEFAULT '7/12', record_json TEXT NOT NULL DEFAULT '{}', status TEXT NOT NULL DEFAULT 'unverified', version INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX IF NOT EXISTS idx_land_village_survey ON land_records(village,survey_no);
CREATE TABLE IF NOT EXISTS mutation_applications(id TEXT PRIMARY KEY, land_record_id TEXT REFERENCES land_records(id), applicant TEXT NOT NULL, mutation_type TEXT NOT NULL, details TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'submitted', assigned_unit_id TEXT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS risk_assessments(id TEXT PRIMARY KEY, land_record_id TEXT REFERENCES land_records(id), score REAL NOT NULL, level TEXT NOT NULL, factors_json TEXT NOT NULL, reviewed_by TEXT, review_status TEXT NOT NULL DEFAULT 'pending', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS evidence_items(id TEXT PRIMARY KEY, case_ref TEXT NOT NULL, filename TEXT NOT NULL, sha256 TEXT NOT NULL, storage_path TEXT, acquired_by TEXT NOT NULL, acquired_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, metadata_json TEXT NOT NULL DEFAULT '{}');
CREATE TABLE IF NOT EXISTS custody_events(id TEXT PRIMARY KEY, evidence_id TEXT NOT NULL REFERENCES evidence_items(id), action TEXT NOT NULL, actor TEXT NOT NULL, notes TEXT, event_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS evidence_access_logs(id TEXT PRIMARY KEY, evidence_id TEXT NOT NULL REFERENCES evidence_items(id), actor TEXT NOT NULL, action TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS land_parcels(id TEXT PRIMARY KEY, land_record_id TEXT REFERENCES land_records(id), parcel_code TEXT NOT NULL, geom_geojson TEXT, centroid_lat REAL, centroid_lon REAL, source_label TEXT NOT NULL DEFAULT 'demo');
CREATE TABLE IF NOT EXISTS field_observations(id TEXT PRIMARY KEY, parcel_id TEXT REFERENCES land_parcels(id), officer TEXT NOT NULL, observation TEXT NOT NULL, latitude REAL, longitude REAL, observed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, sync_status TEXT NOT NULL DEFAULT 'synced');
CREATE TABLE IF NOT EXISTS citizen_profiles(id TEXT PRIMARY KEY, user_id TEXT REFERENCES users(id), display_name TEXT NOT NULL, preferred_language TEXT NOT NULL DEFAULT 'mr');
CREATE TABLE IF NOT EXISTS service_requests(id TEXT PRIMARY KEY, applicant TEXT NOT NULL, service_type TEXT NOT NULL, details TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'submitted', unit_id TEXT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS grievances(id TEXT PRIMARY KEY, applicant TEXT NOT NULL, category TEXT NOT NULL, description TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'open', unit_id TEXT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS notifications(id TEXT PRIMARY KEY, recipient TEXT NOT NULL, channel TEXT NOT NULL DEFAULT 'in_app', message TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'queued', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS audit_events(id TEXT PRIMARY KEY, actor TEXT NOT NULL, role TEXT NOT NULL, action TEXT NOT NULL, entity_type TEXT NOT NULL, entity_id TEXT, details_json TEXT NOT NULL DEFAULT '{}', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS ledger_events(seq INTEGER PRIMARY KEY AUTOINCREMENT, event_id TEXT UNIQUE NOT NULL, event_type TEXT NOT NULL, entity_id TEXT, payload_hash TEXT NOT NULL, previous_hash TEXT NOT NULL, event_hash TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS ledger_verification_runs(id TEXT PRIMARY KEY, valid INTEGER NOT NULL, checked_count INTEGER NOT NULL, message TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS sla_metrics(id TEXT PRIMARY KEY, unit_id TEXT, service_type TEXT NOT NULL, target_days INTEGER NOT NULL, actual_days REAL, status TEXT NOT NULL, measured_on TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS system_health_events(id TEXT PRIMARY KEY, component TEXT NOT NULL, severity TEXT NOT NULL, message TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS mutation_notices(id TEXT PRIMARY KEY, mutation_id TEXT NOT NULL REFERENCES mutation_applications(id), notice_no TEXT UNIQUE NOT NULL, recipient TEXT NOT NULL, notice_text TEXT NOT NULL, served_by TEXT, served_at TEXT, response_due TEXT, status TEXT NOT NULL DEFAULT 'issued', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS mutation_objections(id TEXT PRIMARY KEY, notice_id TEXT NOT NULL REFERENCES mutation_notices(id), objector TEXT NOT NULL, grounds TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'received', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS land_disputes(id TEXT PRIMARY KEY, land_record_id TEXT REFERENCES land_records(id), village TEXT NOT NULL, survey_no TEXT NOT NULL, dispute_type TEXT NOT NULL, case_ref TEXT, details TEXT NOT NULL, risk_level TEXT NOT NULL DEFAULT 'review', status TEXT NOT NULL DEFAULT 'open', created_by TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS mobile_sync_queue(id TEXT PRIMARY KEY, device_id TEXT NOT NULL, officer TEXT NOT NULL, payload_json TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'queued', sync_result TEXT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, synced_at TEXT);
CREATE TABLE IF NOT EXISTS integration_connectors(id TEXT PRIMARY KEY, name TEXT NOT NULL, system_code TEXT UNIQUE NOT NULL, base_url TEXT, auth_mode TEXT NOT NULL DEFAULT 'pending_approval', status TEXT NOT NULL DEFAULT 'not_configured', notes TEXT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS field_incidents(id TEXT PRIMARY KEY, incident_type TEXT NOT NULL, village TEXT NOT NULL, survey_no TEXT, description TEXT NOT NULL, severity TEXT NOT NULL DEFAULT 'medium', latitude REAL, longitude REAL, evidence_ref TEXT, status TEXT NOT NULL DEFAULT 'reported', reported_by TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS fraud_assessments(id TEXT PRIMARY KEY, land_record_id TEXT, village TEXT NOT NULL DEFAULT '', survey_no TEXT NOT NULL DEFAULT '', applicant TEXT NOT NULL DEFAULT '', score REAL NOT NULL, level TEXT NOT NULL, factors_json TEXT NOT NULL, model_version TEXT NOT NULL, created_by TEXT NOT NULL, review_status TEXT NOT NULL DEFAULT 'pending', reviewed_by TEXT, review_notes TEXT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, reviewed_at TEXT);
CREATE INDEX IF NOT EXISTS idx_fraud_level_status ON fraud_assessments(level,review_status,created_at);
CREATE TABLE IF NOT EXISTS fraud_document_fingerprints(id TEXT PRIMARY KEY, assessment_id TEXT NOT NULL REFERENCES fraud_assessments(id), land_record_id TEXT, sha256 TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX IF NOT EXISTS idx_fraud_doc_hash ON fraud_document_fingerprints(sha256);

'''

def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn=sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory=sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON')
    return conn

def init_db():
    with connect() as c: c.executescript(SCHEMA)

def rows(sql, params=()):
    with connect() as c: return [dict(r) for r in c.execute(sql, params).fetchall()]
