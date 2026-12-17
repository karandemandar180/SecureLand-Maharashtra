"""SecureLand governance extension: workflow, registers, audit and access controls.
This is an application prototype; it does not confer statutory authority.
"""
from __future__ import annotations
import hashlib, json, sqlite3
from datetime import datetime, timezone
from pathlib import Path

from database import get_db_path

BASE = Path(__file__).resolve().parent
DB = Path(get_db_path())

def utcnow():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

from contextlib import contextmanager

@contextmanager
def db():
    c = sqlite3.connect(DB, timeout=30)
    try:
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys=ON")
        c.execute("PRAGMA busy_timeout=30000")
        yield c
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()

def init_governance():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS geo_admin_units(
          id INTEGER PRIMARY KEY, state TEXT NOT NULL DEFAULT 'Maharashtra',
          district TEXT NOT NULL, taluka TEXT NOT NULL, village TEXT NOT NULL,
          village_code TEXT, created_at TEXT NOT NULL,
          UNIQUE(district,taluka,village));
        CREATE TABLE IF NOT EXISTS citizen_profiles(
          id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE,
          full_name TEXT NOT NULL, mobile TEXT, email TEXT, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS mutation_applications(
          id INTEGER PRIMARY KEY, application_no TEXT NOT NULL UNIQUE,
          record_id INTEGER, applicant TEXT NOT NULL, applicant_contact TEXT,
          district TEXT NOT NULL, taluka TEXT NOT NULL, village TEXT NOT NULL,
          survey_no TEXT NOT NULL, mutation_type TEXT NOT NULL, details TEXT NOT NULL,
          status TEXT NOT NULL DEFAULT 'SUBMITTED', assigned_to TEXT,
          officer_note TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
          FOREIGN KEY(record_id) REFERENCES land_records(id));
        CREATE TABLE IF NOT EXISTS grievances(
          id INTEGER PRIMARY KEY, ticket_no TEXT NOT NULL UNIQUE,
          applicant TEXT NOT NULL, contact TEXT, category TEXT NOT NULL,
          subject TEXT NOT NULL, description TEXT NOT NULL,
          status TEXT NOT NULL DEFAULT 'OPEN', assigned_to TEXT, resolution TEXT,
          created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS workflow_events(
          id INTEGER PRIMARY KEY, entity_type TEXT NOT NULL, entity_id INTEGER NOT NULL,
          from_status TEXT, to_status TEXT NOT NULL, actor TEXT NOT NULL,
          remarks TEXT, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS system_users(
          id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE,
          full_name TEXT NOT NULL, role TEXT NOT NULL,
          district TEXT, taluka TEXT, active INTEGER NOT NULL DEFAULT 1,
          created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS document_register(
          id INTEGER PRIMARY KEY, reference_no TEXT NOT NULL,
          document_type TEXT NOT NULL, title TEXT NOT NULL,
          file_name TEXT, sha256 TEXT, uploaded_by TEXT NOT NULL,
          created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS notifications(
          id INTEGER PRIMARY KEY, recipient TEXT NOT NULL, channel TEXT NOT NULL,
          message TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'QUEUED',
          created_at TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS idx_mutation_status ON mutation_applications(status);
        CREATE INDEX IF NOT EXISTS idx_grievance_status ON grievances(status);
        CREATE INDEX IF NOT EXISTS idx_workflow_entity ON workflow_events(entity_type,entity_id);
        """)
        # Seed demo-only administrative units; replace with verified official master data.
        c.execute("INSERT OR IGNORE INTO geo_admin_units(district,taluka,village,created_at) VALUES(?,?,?,?)",
                  ("Satara","Satara","Demo Village",utcnow()))

def audit(actor, action, details=""):
    with db() as c:
        c.execute("INSERT INTO audit_log(actor,action,details,timestamp) VALUES(?,?,?,?)",
                  (str(actor),str(action),str(details),utcnow()))

def create_mutation(applicant, contact, district, taluka, village, survey_no,
                    mutation_type, details):
    stamp=utcnow()
    with db() as c:
        cur=c.execute("""INSERT INTO mutation_applications
          (application_no,applicant,applicant_contact,district,taluka,village,
           survey_no,mutation_type,details,status,created_at,updated_at)
          VALUES('PENDING',?,?,?,?,?,?,?,?, 'SUBMITTED',?,?)""",
          (applicant,contact,district,taluka,village,survey_no,mutation_type,details,stamp,stamp))
        app_id=cur.lastrowid
        app_no=f"SL-MUT-{stamp[:4]}-{app_id:06d}"
        c.execute("UPDATE mutation_applications SET application_no=? WHERE id=?",(app_no,app_id))
        c.execute("INSERT INTO workflow_events(entity_type,entity_id,from_status,to_status,actor,remarks,created_at) VALUES('MUTATION',?,NULL,'SUBMITTED',?,?,?)",
                  (app_id,applicant,"Application submitted",stamp))
    audit(applicant,"MUTATION_SUBMITTED",app_no)
    return app_no

def list_mutations(status=None):
    with db() as c:
        q="SELECT * FROM mutation_applications"
        args=[]
        if status and status!="ALL": q+=" WHERE status=?"; args.append(status)
        q+=" ORDER BY id DESC"
        return [dict(r) for r in c.execute(q,args).fetchall()]

def update_mutation(app_id, status, actor, remarks="", assigned_to=None):
    allowed={"UNDER_REVIEW","CLARIFICATION_REQUIRED","RECOMMENDED","APPROVED","REJECTED"}
    if status not in allowed: raise ValueError("Unsupported workflow status")
    stamp=utcnow()
    with db() as c:
        row=c.execute("SELECT status FROM mutation_applications WHERE id=?",(int(app_id),)).fetchone()
        if not row: raise ValueError("Application not found")
        old=row["status"]
        c.execute("""UPDATE mutation_applications SET status=?, officer_note=?,
                  assigned_to=COALESCE(?,assigned_to), updated_at=? WHERE id=?""",
                  (status,remarks,assigned_to,stamp,int(app_id)))
        c.execute("""INSERT INTO workflow_events(entity_type,entity_id,from_status,to_status,actor,remarks,created_at)
                  VALUES('MUTATION',?,?,?,?,?,?)""",(int(app_id),old,status,actor,remarks,stamp))
    audit(actor,"MUTATION_STATUS_CHANGED",f"{app_id}: {old} -> {status}; {remarks}")

def create_grievance(applicant, contact, category, subject, description):
    stamp=utcnow()
    with db() as c:
        cur=c.execute("""INSERT INTO grievances(ticket_no,applicant,contact,category,subject,
          description,status,created_at,updated_at) VALUES('PENDING',?,?,?,?,?,'OPEN',?,?)""",
          (applicant,contact,category,subject,description,stamp,stamp))
        gid=cur.lastrowid
        ticket=f"SL-GRV-{stamp[:4]}-{gid:06d}"
        c.execute("UPDATE grievances SET ticket_no=? WHERE id=?",(ticket,gid))
        c.execute("""INSERT INTO workflow_events(entity_type,entity_id,from_status,to_status,actor,remarks,created_at)
          VALUES('GRIEVANCE',?,NULL,'OPEN',?,'Grievance registered',?)""",(gid,applicant,stamp))
    audit(applicant,"GRIEVANCE_CREATED",ticket)
    return ticket

def list_grievances():
    with db() as c:
        return [dict(r) for r in c.execute("SELECT * FROM grievances ORDER BY id DESC").fetchall()]

def update_grievance(gid,status,actor,resolution="",assigned_to=None):
    if status not in {"IN_PROGRESS","AWAITING_CITIZEN","RESOLVED","CLOSED"}:
        raise ValueError("Unsupported grievance status")
    stamp=utcnow()
    with db() as c:
        row=c.execute("SELECT status FROM grievances WHERE id=?",(int(gid),)).fetchone()
        if not row: raise ValueError("Grievance not found")
        old=row["status"]
        c.execute("""UPDATE grievances SET status=?,resolution=?,assigned_to=COALESCE(?,assigned_to),
          updated_at=? WHERE id=?""",(status,resolution,assigned_to,stamp,int(gid)))
        c.execute("""INSERT INTO workflow_events(entity_type,entity_id,from_status,to_status,actor,remarks,created_at)
          VALUES('GRIEVANCE',?,?,?,?,?,?)""",(int(gid),old,status,actor,resolution,stamp))
    audit(actor,"GRIEVANCE_STATUS_CHANGED",f"{gid}: {old} -> {status}")

def add_document(reference_no, document_type, title, file_name, file_bytes, actor):
    digest=hashlib.sha256(file_bytes).hexdigest() if file_bytes else None
    with db() as c:
        cur=c.execute("""INSERT INTO document_register(reference_no,document_type,title,file_name,sha256,uploaded_by,created_at)
          VALUES(?,?,?,?,?,?,?)""",(reference_no,document_type,title,file_name,digest,actor,utcnow()))
        doc_id=cur.lastrowid
    audit(actor,"DOCUMENT_REGISTERED",f"Document #{doc_id}; SHA256={digest}")
    return doc_id,digest

def dashboard_counts():
    tables=["land_records","mutation_applications","grievances","evidence","document_register","audit_log"]
    with db() as c:
        return {t:c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables}

def workflow_history(entity_type, entity_id):
    with db() as c:
        return [dict(r) for r in c.execute("""SELECT * FROM workflow_events
          WHERE entity_type=? AND entity_id=? ORDER BY id""",(entity_type,int(entity_id))).fetchall()]
