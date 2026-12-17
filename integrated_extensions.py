"""SecureLand integrated extension services (prototype adapters; no government access implied)."""
from __future__ import annotations
import hashlib, json, shutil, sqlite3, os
from pathlib import Path
from datetime import datetime, timezone
from database import DB, conn, add_audit, get_land_record

ROOT = Path(__file__).resolve().parent
BACKUP_DIR = ROOT / 'backups'

def stamp(): return datetime.now(timezone.utc).isoformat(timespec='seconds')

def init_extensions():
    with conn() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS gis_locations(id INTEGER PRIMARY KEY, record_id INTEGER, district TEXT, taluka TEXT, village TEXT, latitude REAL, longitude REAL, notes TEXT, created_at TEXT, FOREIGN KEY(record_id) REFERENCES land_records(id));
        CREATE TABLE IF NOT EXISTS integration_events(id INTEGER PRIMARY KEY, provider TEXT, operation TEXT, status TEXT, detail TEXT, created_at TEXT);
        CREATE TABLE IF NOT EXISTS signature_requests(id INTEGER PRIMARY KEY, reference_no TEXT, signer TEXT, status TEXT, note TEXT, created_at TEXT);
        CREATE TABLE IF NOT EXISTS notification_queue(id INTEGER PRIMARY KEY, recipient TEXT, channel TEXT, message TEXT, status TEXT, created_at TEXT);
        CREATE TABLE IF NOT EXISTS mfa_secrets(username TEXT PRIMARY KEY, secret TEXT NOT NULL, enabled INTEGER DEFAULT 0, updated_at TEXT);
        CREATE TABLE IF NOT EXISTS backup_history(id INTEGER PRIMARY KEY, path TEXT, sha256 TEXT, status TEXT, created_at TEXT);
        CREATE TABLE IF NOT EXISTS system_errors(id INTEGER PRIMARY KEY, module TEXT, error TEXT, created_at TEXT);
        CREATE TABLE IF NOT EXISTS security_events(id INTEGER PRIMARY KEY, actor TEXT, event TEXT, detail TEXT, created_at TEXT);
        ''')

def record_error(module, error):
    with conn() as c: c.execute('INSERT INTO system_errors(module,error,created_at) VALUES(?,?,?)',(str(module),str(error)[:2000],stamp()))

def save_gis(record_id, district, taluka, village, lat, lon, notes=''):
    if not (-90 <= float(lat) <= 90 and -180 <= float(lon) <= 180): raise ValueError('Invalid latitude/longitude')
    if not get_land_record(record_id): raise ValueError('Land record not found')
    with conn() as c:
        cur=c.execute('INSERT INTO gis_locations(record_id,district,taluka,village,latitude,longitude,notes,created_at) VALUES(?,?,?,?,?,?,?,?)',(int(record_id),district,taluka,village,float(lat),float(lon),notes,stamp()))
        rid=cur.lastrowid
    add_audit('SYSTEM','GIS_LOCATION_SAVED',f'GIS row #{rid} for land record #{record_id}')
    return rid

def get_gis():
    with conn() as c: return [dict(r) for r in c.execute('SELECT * FROM gis_locations ORDER BY id DESC').fetchall()]

def log_integration(provider, operation, status, detail=''):
    with conn() as c: c.execute('INSERT INTO integration_events(provider,operation,status,detail,created_at) VALUES(?,?,?,?,?)',(provider,operation,status,detail,stamp()))

def integration_status():
    with conn() as c: return [dict(r) for r in c.execute('SELECT * FROM integration_events ORDER BY id DESC LIMIT 200').fetchall()]

def request_esign(reference_no, signer, note=''):
    # Workflow placeholder only; this does NOT create a legally valid electronic signature.
    with conn() as c:
        cur=c.execute("INSERT INTO signature_requests(reference_no,signer,status,note,created_at) VALUES(?,?,'PENDING_AUTHORIZED_PROVIDER',?,?)",(reference_no,signer,note,stamp()))
        sid=cur.lastrowid
    log_integration('eSign adapter','REQUEST','PENDING_AUTHORIZED_PROVIDER',f'Request #{sid}; connect licensed provider after approval')
    return sid

def queue_notification(recipient, channel, message):
    if channel not in {'SMS','EMAIL','IN_APP'}: raise ValueError('Unsupported channel')
    with conn() as c:
        cur=c.execute("INSERT INTO notification_queue(recipient,channel,message,status,created_at) VALUES(?,?,?,'QUEUED',?)",(recipient,channel,message,stamp()))
        return cur.lastrowid

def get_notifications():
    with conn() as c: return [dict(r) for r in c.execute('SELECT * FROM notification_queue ORDER BY id DESC LIMIT 200').fetchall()]

def make_backup():
    BACKUP_DIR.mkdir(exist_ok=True)
    src=Path(DB); dest=BACKUP_DIR/f"secureland_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
    # SQLite online backup API avoids copying a live database file directly.
    src_conn=sqlite3.connect(src); dst_conn=sqlite3.connect(dest)
    try: src_conn.backup(dst_conn)
    finally: dst_conn.close(); src_conn.close()
    digest=hashlib.sha256(dest.read_bytes()).hexdigest()
    with conn() as c: c.execute('INSERT INTO backup_history(path,sha256,status,created_at) VALUES(?,?,?,?)',(str(dest),digest,'CREATED',stamp()))
    add_audit('SYSTEM','DATABASE_BACKUP_CREATED',str(dest))
    return {'path':str(dest),'sha256':digest,'status':'CREATED'}

def backup_history():
    with conn() as c: return [dict(r) for r in c.execute('SELECT * FROM backup_history ORDER BY id DESC').fetchall()]

def check_database():
    with conn() as c:
        integrity=c.execute('PRAGMA integrity_check').fetchone()[0]
        fk=c.execute('PRAGMA foreign_key_check').fetchall()
        tables=[r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
    return {'integrity':integrity,'foreign_key_violations':len(fk),'tables':len(tables),'status':'PASS' if integrity=='ok' and not fk else 'FAIL'}

def ai_risk_explanation(record_id):
    # Transparent rule-based triage, not a predictive/validated AI model or legal decision.
    from database import analyze_land_record
    result=analyze_land_record(record_id)
    result['model_type']='RULE_BASED_DEMO'
    result['disclaimer']='Decision-support flag only; human verification required.'
    return result

def module_catalog():
    return [
      ('01','Admin dashboard','Operational counts and status'),('02','Citizen portal','Citizen-facing demo workflows'),('03','Talathi portal','Field officer workflow'),('04','Tahsildar portal','Review and decision workflow'),('05','Land register','Prototype land-record entries'),('06','Mutation workflow','Mutation application lifecycle'),('07','Grievance management','Ticket registration and tracking'),('08','Document register','Document metadata and SHA-256'),('09','Workflow history','Status transition history'),('10','Role-based access','Role-gated prototype login'),('11','Digital forensics','Evidence file analysis adapters'),('12','SHA-256 integrity','File/record hash checks'),('13','Hash-linked ledger','Tamper-evident local ledger'),('14','Evidence management','Evidence intake and storage'),('15','Chain of custody','Evidence handover log'),('16','Risk scoring','Transparent rule-based risk flags'),('17','Audit trail','System activity records'),('18','Authentication','Secret-based demo authentication'),('19','PDF reporting','Evidence report generation'),('20','CSV export','Tabular export'),('21','JSON export','Structured export'),('22','Database backup','SQLite online backup'),('23','Error logging','Application error records'),('24','Unit tests','Function-level test suite'),('25','Integration tests','Cross-module checks'),('26','End-to-end checks','Core workflow checks'),('27','Integrity verification','Database and ledger verification'),('28','7/12 and 8A adapter','Integration-ready placeholder; no official data'),('29','Property card adapter','Integration-ready placeholder; no official data'),('30','GIS mapping','Coordinates and map-ready location register'),('31','Government API adapter','Authorization/configuration placeholder'),('32','Advanced AI fraud analysis','Rule-based baseline; validated ML not included'),('33','eSign adapter','Authorized provider workflow placeholder'),('34','SMS/email notifications','Queue only; provider credentials required'),('35','MFA readiness','MFA schema/security extension; TOTP provider integration pending'),('36','PostgreSQL readiness','SQLite now; PostgreSQL migration not activated'),('37','Disaster recovery','Backup history and integrity verification')]
