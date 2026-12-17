import hashlib, os, sqlite3, uuid
from pathlib import Path
from datetime import datetime, timezone
import pandas as pd

BASE=Path(__file__).resolve().parent
DATA_DIR=Path(os.environ.get("SECURELAND_DATA_DIR", str(BASE))).expanduser()
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB=DATA_DIR/"secureland.db"
EVIDENCE_DIR=DATA_DIR/"evidence"
EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
CITIZEN_UPLOAD_DIR=DATA_DIR/"citizen_uploads"
CITIZEN_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

def now(): return datetime.now(timezone.utc).isoformat(timespec="seconds")
def get_db_path(): return str(DB)
from contextlib import contextmanager

@contextmanager
def conn():
    c=sqlite3.connect(DB,timeout=30)
    try:
        c.row_factory=sqlite3.Row
        c.execute("PRAGMA foreign_keys=ON")
        yield c
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()

def init_db():
    with conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS land_records(id INTEGER PRIMARY KEY, village TEXT NOT NULL, owner TEXT NOT NULL, survey_no TEXT NOT NULL, record_hash TEXT NOT NULL, created_at TEXT NOT NULL, created_by TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS evidence(evidence_id INTEGER PRIMARY KEY, case_ref TEXT, filename TEXT NOT NULL, filepath TEXT NOT NULL, sha256 TEXT NOT NULL, size_bytes INTEGER NOT NULL, collected_by TEXT NOT NULL, collected_at TEXT NOT NULL, notes TEXT);
        CREATE TABLE IF NOT EXISTS custody_events(id INTEGER PRIMARY KEY, evidence_id INTEGER NOT NULL, action TEXT NOT NULL, actor TEXT NOT NULL, timestamp TEXT NOT NULL, notes TEXT, FOREIGN KEY(evidence_id) REFERENCES evidence(evidence_id));
        CREATE TABLE IF NOT EXISTS tool_results(id INTEGER PRIMARY KEY, evidence_id INTEGER NOT NULL, tool_name TEXT NOT NULL, status TEXT NOT NULL, output TEXT, actor TEXT NOT NULL, timestamp TEXT NOT NULL, FOREIGN KEY(evidence_id) REFERENCES evidence(evidence_id));
        CREATE TABLE IF NOT EXISTS audit_log(id INTEGER PRIMARY KEY, actor TEXT NOT NULL, action TEXT NOT NULL, details TEXT, timestamp TEXT NOT NULL);
        """)

def add_audit(actor,action,details=""):
    with conn() as c: c.execute("INSERT INTO audit_log(actor,action,details,timestamp) VALUES(?,?,?,?)",(actor,action,details,now()))
def get_audit_log():
    with conn() as c: return pd.read_sql_query("SELECT * FROM audit_log ORDER BY id DESC LIMIT 1000",c)
def add_land_record(village,owner,survey_no,actor):
    digest=hashlib.sha256(f"{village}|{owner}|{survey_no}".encode()).hexdigest()
    with conn() as c:
        cur=c.execute("INSERT INTO land_records(village,owner,survey_no,record_hash,created_at,created_by) VALUES(?,?,?,?,?,?)",(village,owner,survey_no,digest,now(),actor))
        rid=cur.lastrowid
    add_audit(actor,"LAND_RECORD_CREATED",f"Record #{rid}"); return rid,digest
def get_land_records():
    with conn() as c: return pd.read_sql_query("SELECT * FROM land_records ORDER BY id DESC",c)
def add_evidence(filename,data,case_ref,actor,notes):
    suffix=Path(filename).suffix[:20]; safe=Path(filename).name
    path=EVIDENCE_DIR/(uuid.uuid4().hex+suffix); path.write_bytes(data)
    digest=hashlib.sha256(data).hexdigest(); stamp=now()
    with conn() as c:
        cur=c.execute("INSERT INTO evidence(case_ref,filename,filepath,sha256,size_bytes,collected_by,collected_at,notes) VALUES(?,?,?,?,?,?,?,?)",
                      (case_ref,safe,str(path),digest,len(data),actor,stamp,notes))
        eid=cur.lastrowid
        c.execute("INSERT INTO custody_events(evidence_id,action,actor,timestamp,notes) VALUES(?,?,?,?,?)",(eid,"ACQUIRED",actor,stamp,notes or "File acquired; SHA-256 recorded."))
    return eid,str(path),digest
def list_evidence():
    with conn() as c: return [dict(r) for r in c.execute("SELECT * FROM evidence ORDER BY evidence_id DESC").fetchall()]
def get_evidence(eid):
    with conn() as c:
        r=c.execute("SELECT * FROM evidence WHERE evidence_id=?",(int(eid),)).fetchone()
        return dict(r) if r else None
def verify_evidence(eid):
    r=get_evidence(eid)
    if not r: return {"status":"EVIDENCE NOT FOUND"}
    p=r["filepath"]
    if not p or not os.path.isfile(p): return {"status":"FILE NOT FOUND","recorded_hash":r["sha256"],"current_hash":None}
    h=hashlib.sha256()
    with open(p,"rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    current=h.hexdigest()
    return {"status":"INTEGRITY VERIFIED" if current==r["sha256"] else "INTEGRITY MISMATCH","recorded_hash":r["sha256"],"current_hash":current}
def add_custody_event(eid,action,actor,notes=""):
    with conn() as c: c.execute("INSERT INTO custody_events(evidence_id,action,actor,timestamp,notes) VALUES(?,?,?,?,?)",(int(eid),action,actor,now(),notes))
def get_custody(eid):
    with conn() as c: return pd.read_sql_query("SELECT * FROM custody_events WHERE evidence_id=? ORDER BY id",c,params=(int(eid),))
def save_tool_result(eid,tool,status,output,actor):
    with conn() as c: c.execute("INSERT INTO tool_results(evidence_id,tool_name,status,output,actor,timestamp) VALUES(?,?,?,?,?,?)",(int(eid),tool,status,output,actor,now()))
def get_tool_results(eid):
    with conn() as c: return pd.read_sql_query("SELECT * FROM tool_results WHERE evidence_id=? ORDER BY id",c,params=(int(eid),))

# =====================================================
# SECURELAND - NEW MODULES DATABASE EXTENSION
# =====================================================

def init_new_modules():

    with conn() as c:

        c.executescript("""

        CREATE TABLE IF NOT EXISTS integrity_logs (
            id INTEGER PRIMARY KEY,
            record_id INTEGER NOT NULL,
            record_hash TEXT NOT NULL,
            verified_hash TEXT,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(record_id) REFERENCES land_records(id)
        );

        CREATE TABLE IF NOT EXISTS fraud_risk_logs (
            id INTEGER PRIMARY KEY,
            record_id INTEGER NOT NULL,
            risk_score INTEGER NOT NULL,
            risk_level TEXT NOT NULL,
            findings TEXT,
            analyzed_at TEXT NOT NULL,
            FOREIGN KEY(record_id) REFERENCES land_records(id)
        );

        CREATE TABLE IF NOT EXISTS blockchain_ledger (
            id INTEGER PRIMARY KEY,
            record_id INTEGER NOT NULL,
            action TEXT NOT NULL,
            data_hash TEXT NOT NULL,
            previous_hash TEXT NOT NULL,
            entry_hash TEXT NOT NULL,
            created_at TEXT NOT NULL,
            created_by TEXT NOT NULL,
            FOREIGN KEY(record_id) REFERENCES land_records(id)
        );

        """)


def get_dashboard_summary():

    with conn() as c:

        tables = [
            "land_records",
            "evidence",
            "custody_events",
            "tool_results",
            "audit_log",
            "integrity_logs",
            "fraud_risk_logs",
            "blockchain_ledger"
        ]

        result = {}

        for table in tables:

            total = c.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            result[table] = total

        return result


def get_integrity_history(record_id):

    with conn() as c:

        return pd.read_sql_query(
            """
            SELECT * FROM integrity_logs
            WHERE record_id = ?
            ORDER BY id DESC
            """,
            c,
            params=(int(record_id),)
        )


def get_risk_history(record_id):

    with conn() as c:

        return pd.read_sql_query(
            """
            SELECT * FROM fraud_risk_logs
            WHERE record_id = ?
            ORDER BY id DESC
            """,
            c,
            params=(int(record_id),)
        )


def get_ledger_history():

    with conn() as c:

        return pd.read_sql_query(
            """
            SELECT * FROM blockchain_ledger
            ORDER BY id
            """,
            c
        )

# =====================================================
# MODULE 2: LAND RECORD INTEGRITY VERIFICATION
# =====================================================

def verify_land_record_integrity(record_id):

    record = get_land_record(record_id)

    if not record:
        return {
            "status": "RECORD NOT FOUND"
        }

    original_hash = record["record_hash"]

    payload = (
        f"{record['village']}|"
        f"{record['owner']}|"
        f"{record['survey_no']}"
    )

    current_hash = hashlib.sha256(
        payload.encode("utf-8")
    ).hexdigest()

    status = (
        "INTEGRITY VERIFIED"
        if original_hash == current_hash
        else "INTEGRITY MISMATCH"
    )

    with conn() as c:

        c.execute(
            """
            INSERT INTO integrity_logs
            (
                record_id,
                record_hash,
                verified_hash,
                status,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                int(record_id),
                original_hash,
                current_hash,
                status,
                now()
            )
        )

    add_audit(
        "SYSTEM",
        "LAND_RECORD_INTEGRITY_CHECK",
        f"Record #{record_id}: {status}"
    )

    return {
        "record_id": record_id,
        "recorded_hash": original_hash,
        "verified_hash": current_hash,
        "status": status
    }


def get_integrity_history(record_id):

    with conn() as c:

        return pd.read_sql_query(
            """
            SELECT *
            FROM integrity_logs
            WHERE record_id = ?
            ORDER BY id DESC
            """,
            c,
            params=(int(record_id),)
        )

# =====================================================
# HELPER: GET SINGLE LAND RECORD
# =====================================================

def get_land_record(record_id):

    with conn() as c:

        record = c.execute(
            """
            SELECT *
            FROM land_records
            WHERE id = ?
            """,
            (int(record_id),)
        ).fetchone()

        return dict(record) if record else None

# =====================================================
# MODULE 3: FRAUD RISK DETECTION
# Rule-Based Risk Analysis Prototype
# =====================================================

def analyze_land_record(record_id):

    record = get_land_record(record_id)

    if not record:
        return {
            "status": "RECORD NOT FOUND",
            "record_id": record_id
        }

    score = 0
    findings = []

    # 1. Missing Owner Check
    if not str(record["owner"]).strip():
        score += 30
        findings.append("Owner details missing")

    # 2. Missing Village Check
    if not str(record["village"]).strip():
        score += 30
        findings.append("Village details missing")

    # 3. Missing Survey Number Check
    if not str(record["survey_no"]).strip():
        score += 30
        findings.append("Survey number missing")

    # 4. Duplicate Survey Number Check
    with conn() as c:

        duplicate_count = c.execute(
            """
            SELECT COUNT(*)
            FROM land_records
            WHERE village = ?
            AND survey_no = ?
            AND id != ?
            """,
            (
                record["village"],
                record["survey_no"],
                int(record_id)
            )
        ).fetchone()[0]

    if duplicate_count > 0:
        score += 40
        findings.append(
            "Duplicate survey number found in same village"
        )

    # Maximum score
    score = min(score, 100)

    # 5. Risk Classification
    if score >= 60:
        risk_level = "HIGH"

    elif score >= 30:
        risk_level = "MEDIUM"

    else:
        risk_level = "LOW"

    # 6. Save Risk Analysis
    findings_text = "; ".join(findings)

    with conn() as c:

        c.execute(
            """
            INSERT INTO fraud_risk_logs
            (
                record_id,
                risk_score,
                risk_level,
                findings,
                analyzed_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                int(record_id),
                score,
                risk_level,
                findings_text,
                now()
            )
        )

    # 7. Audit Log
    add_audit(
        "SYSTEM",
        "FRAUD_RISK_ANALYSIS",
        f"Record #{record_id}: {risk_level}, Score: {score}"
    )

    return {
        "record_id": record_id,
        "risk_score": score,
        "risk_level": risk_level,
        "findings": findings,
        "status": "ANALYSIS COMPLETED"
    }


def get_risk_summary():

    with conn() as c:

        return pd.read_sql_query(
            """
            SELECT
                risk_level,
                COUNT(*) AS total
            FROM fraud_risk_logs
            GROUP BY risk_level
            ORDER BY risk_level
            """,
            c
        )

def add_ledger_entry(record_id, action="LAND_RECORD_SNAPSHOT",
                     created_by="SYSTEM"):
    import hashlib

    record = get_land_record(record_id)

    if not record:
        return {"status": "RECORD NOT FOUND"}

    data_hash = str(record["record_hash"])

    with conn() as c:
        previous = c.execute(
            """SELECT entry_hash FROM blockchain_ledger
               ORDER BY id DESC LIMIT 1"""
        ).fetchone()

        previous_hash = previous[0] if previous else "GENESIS"

        created_at = now()

        entry_data = (
            f"{record_id}|{action}|{data_hash}|"
            f"{previous_hash}|{created_at}|{created_by}"
        )

        entry_hash = hashlib.sha256(
            entry_data.encode("utf-8")
        ).hexdigest()

        c.execute(
            """INSERT INTO blockchain_ledger
               (record_id, action, data_hash, previous_hash,
                entry_hash, created_at, created_by)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                int(record_id), action, data_hash,
                previous_hash, entry_hash,
                created_at, created_by
            )
        )

    add_audit(
        created_by,
        "BLOCKCHAIN_LEDGER_ENTRY",
        f"Ledger entry created for record #{record_id}"
    )

    return {
        "record_id": record_id,
        "data_hash": data_hash,
        "previous_hash": previous_hash,
        "entry_hash": entry_hash,
        "status": "LEDGER ENTRY CREATED"
    }


def verify_ledger_chain():
    import hashlib

    with conn() as c:
        rows = c.execute(
            """SELECT id, record_id, action, data_hash,
                      previous_hash, entry_hash,
                      created_at, created_by
               FROM blockchain_ledger ORDER BY id"""
        ).fetchall()

    expected_previous = "GENESIS"

    for row in rows:
        entry = dict(row)

        if entry["previous_hash"] != expected_previous:
            return {
                "status": "CHAIN BROKEN",
                "entry_id": entry["id"]
            }

        entry_data = (
            f'{entry["record_id"]}|{entry["action"]}|'
            f'{entry["data_hash"]}|{entry["previous_hash"]}|'
            f'{entry["created_at"]}|{entry["created_by"]}'
        )

        calculated_hash = hashlib.sha256(
            entry_data.encode("utf-8")
        ).hexdigest()

        if calculated_hash != entry["entry_hash"]:
            return {
                "status": "HASH MISMATCH",
                "entry_id": entry["id"]
            }

        expected_previous = entry["entry_hash"]

    return {
        "total_entries": len(rows),
        "status": "CHAIN VERIFIED"
    }


# --------------------------------------------------
# DATABASE PATH HELPER
# --------------------------------------------------

def get_db_path():
    """Return the active SecureLand SQLite database path."""
    return str(DB)

