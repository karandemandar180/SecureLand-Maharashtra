

"""
SECURELAND MAHARASHTRA
CENTRALIZED DETECTION ENGINE
Rule-Based Detection + AI/ML Extension Framework

Educational / Research Prototype Only.
Detection findings are indicators, not proof of fraud.
"""

import os
import re
import json
import hashlib
import sqlite3
import mimetypes

from pathlib import Path
from datetime import datetime, timezone
from difflib import unified_diff
from database import get_db_path


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(get_db_path())

MAX_FILE_SIZE = 50 * 1024 * 1024

SUPPORTED_SERVICES = [
    "7/12 Record",
    "8A Record",
    "Mutation Record",
    "Property Card",
    "Land Map",
    "Document",
    "Signature Reference",
    "Metadata",
    "Digital Evidence",
    "Digital Forensics",
    "Fraud Risk",
    "User Activity",
    "Government Workflow",
    "Audit Logs",
    "Blockchain Ledger",
    "General Document"
]


# --------------------------------------------------
# DATABASE INITIALIZATION
# --------------------------------------------------

def init_detection_db():

    with sqlite3.connect(DB_PATH) as con:

        con.execute("""
            CREATE TABLE IF NOT EXISTS detection_findings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                service TEXT,
                filename TEXT,
                sha256 TEXT,
                risk_score INTEGER,
                status TEXT,
                findings TEXT,
                generated_by TEXT,
                created_at TEXT
            )
        """)

        con.commit()


# --------------------------------------------------
# BASIC UTILITIES
# --------------------------------------------------

def current_time():

    return datetime.now(timezone.utc).isoformat()


def sha256_file(filepath):

    h = hashlib.sha256()

    with open(filepath, "rb") as f:

        for chunk in iter(
            lambda: f.read(1024 * 1024),
            b""
        ):

            h.update(chunk)

    return h.hexdigest()


def add_finding(
    findings,
    level,
    title,
    detail,
    points=0
):

    findings.append({
        "level": str(level).upper(),
        "title": str(title),
        "detail": str(detail),
        "points": max(0, int(points))
    })


def deduplicate_findings(findings):

    unique = []
    seen = set()

    for item in findings:

        key = (
            item.get("level"),
            item.get("title"),
            item.get("detail"),
            item.get("points")
        )

        if key not in seen:

            seen.add(key)
            unique.append(item)

    return unique


def get_risk_status(score):

    score = max(0, min(100, int(score)))

    if score >= 60:
        return "HIGH RISK INDICATOR"

    if score >= 25:
        return "REVIEW REQUIRED"

    return "LOW INDICATOR SCORE"


# --------------------------------------------------
# FILE SIGNATURE DETECTION
# --------------------------------------------------

def detect_file_signature(filepath):

    p = Path(filepath)

    if not p.is_file():
        raise FileNotFoundError("File not found.")

    with open(p, "rb") as f:
        header = f.read(16)

    ext = p.suffix.lower()

    signatures = {
        ".pdf": b"%PDF-",
        ".png": b"\x89PNG\r\n\x1a\n",
        ".jpg": b"\xff\xd8\xff",
        ".jpeg": b"\xff\xd8\xff",
        ".gif": b"GIF8",
        ".zip": b"PK\x03\x04"
    }

    expected = signatures.get(ext)

    if expected:

        if header.startswith(expected):
            return "MATCH"

        return "EXTENSION_SIGNATURE_MISMATCH"

    return "UNKNOWN_OR_UNCHECKED"


# --------------------------------------------------
# DOCUMENT METADATA
# --------------------------------------------------

def extract_metadata(filepath):

    p = Path(filepath)

    if not p.is_file():
        raise FileNotFoundError("File not found.")

    metadata = {
        "filename": p.name,
        "extension": p.suffix.lower(),
        "size_bytes": p.stat().st_size,
        "mime_type": mimetypes.guess_type(p.name)[0],
        "modified_time": datetime.fromtimestamp(
            p.stat().st_mtime,
            timezone.utc
        ).isoformat()
    }

    # Optional image metadata

    if p.suffix.lower() in (
        ".jpg", ".jpeg", ".png", ".tiff"
    ):

        try:

            from PIL import Image

            with Image.open(p) as img:

                metadata["image_format"] = img.format
                metadata["image_size"] = img.size
                metadata["image_metadata_available"] = True

        except ImportError:

            metadata["image_metadata_available"] = (
                "Pillow not installed"
            )

        except Exception as exc:

            metadata["image_metadata_error"] = str(exc)

    # Basic PDF metadata inspection

    if p.suffix.lower() == ".pdf":

        try:

            with open(p, "rb") as f:
                content = f.read(2 * 1024 * 1024)

            metadata["pdf_header_valid"] = (
                content.startswith(b"%PDF-")
            )

            metadata["pdf_has_metadata_markers"] = (
                b"/Metadata" in content
                or b"/Info" in content
            )

        except Exception as exc:

            metadata["pdf_error"] = str(exc)

    return metadata


# --------------------------------------------------
# DOCUMENT DETECTION
# --------------------------------------------------

def detect_document(filepath):

    findings = []
    p = Path(filepath)

    if not p.is_file():

        raise FileNotFoundError(
            "Uploaded document not found."
        )

    size = p.stat().st_size

    if size == 0:

        add_finding(
            findings,
            "HIGH",
            "Empty File",
            "Uploaded file has zero bytes.",
            40
        )

    if size > MAX_FILE_SIZE:

        add_finding(
            findings,
            "MEDIUM",
            "Large File",
            "File exceeds the prototype size limit of 50 MB.",
            10
        )

    signature = detect_file_signature(p)

    if signature == "EXTENSION_SIGNATURE_MISMATCH":

        add_finding(
            findings,
            "HIGH",
            "File Signature Mismatch",
            "File extension and detected file signature differ.",
            35
        )

    metadata = extract_metadata(p)

    if not findings:

        add_finding(
            findings,
            "INFO",
            "Basic File Checks Passed",
            "No issue was detected by the basic file checks.",
            0
        )

    findings = deduplicate_findings(findings)

    return {
        "service": "Document Detection",
        "filename": p.name,
        "sha256": sha256_file(p),
        "signature": signature,
        "metadata": metadata,
        "risk_score": calculate_risk(findings),
        "status": get_risk_status(calculate_risk(findings)),
        "findings": findings
    }


# --------------------------------------------------
# ORIGINAL VS UPLOADED FILE COMPARISON
# --------------------------------------------------

def compare_files(original_path, uploaded_path):

    original = Path(original_path)
    uploaded = Path(uploaded_path)

    if not original.is_file():
        raise FileNotFoundError("Original file not found.")

    if not uploaded.is_file():
        raise FileNotFoundError("Uploaded file not found.")

    original_hash = sha256_file(original)
    uploaded_hash = sha256_file(uploaded)

    same = original_hash == uploaded_hash

    result = {
        "original_hash": original_hash,
        "uploaded_hash": uploaded_hash,
        "identical": same,
        "status": "MATCH" if same else "HASH_MISMATCH",
        "message": (
            "Both files are byte-identical."
            if same
            else
            "Files differ. This does not by itself prove tampering."
        )
    }

    text_extensions = [
        ".txt", ".csv", ".json", ".xml"
    ]

    if (
        original.suffix.lower() in text_extensions
        and uploaded.suffix.lower() in text_extensions
    ):

        try:

            old = original.read_text(
                encoding="utf-8",
                errors="replace"
            ).splitlines()

            new = uploaded.read_text(
                encoding="utf-8",
                errors="replace"
            ).splitlines()

            result["text_diff"] = list(
                unified_diff(
                    old,
                    new,
                    fromfile="Original",
                    tofile="Uploaded",
                    lineterm=""
                )
            )

        except Exception as exc:

            result["text_diff_error"] = str(exc)

    return result


# --------------------------------------------------
# LAND RECORD DETECTION
# --------------------------------------------------

def detect_land_record(
    record,
    reference=None,
    existing_records=None
):

    findings = []

    required = [
        "village",
        "owner",
        "survey_no"
    ]

    for field in required:

        if not str(record.get(field, "")).strip():

            add_finding(
                findings,
                "MEDIUM",
                "Missing Land Record Field",
                f"Missing field: {field}",
                10
            )

    survey = str(
        record.get("survey_no", "")
    ).strip()

    village = str(
        record.get("village", "")
    ).strip()

    if existing_records is not None:

        for old in existing_records:

            old_survey = str(
                old.get("survey_no", "")
            ).strip()

            old_village = str(
                old.get("village", "")
            ).strip()

            if (
                survey
                and survey == old_survey
                and village == old_village
            ):

                add_finding(
                    findings,
                    "MEDIUM",
                    "Duplicate Survey Number",
                    "Matching survey number exists in the supplied village records. Verify jurisdiction.",
                    20
                )

    if reference:

        for field in required:

            old_value = str(
                reference.get(field, "")
            ).strip()

            new_value = str(
                record.get(field, "")
            ).strip()

            if old_value != new_value:

                add_finding(
                    findings,
                    "HIGH",
                    "Record Difference",
                    f"{field}: reference differs from current record.",
                    25
                )

    findings = deduplicate_findings(findings)

    if not findings:

        add_finding(
            findings,
            "INFO",
            "Basic Record Checks Passed",
            "No configured rule detected a discrepancy.",
            0
        )

    return {
        "service": "Land Record Detection",
        "risk_score": calculate_risk(findings),
        "status": get_risk_status(calculate_risk(findings)),
        "findings": findings
    }


# --------------------------------------------------
# FRAUD RISK RULE ENGINE
# --------------------------------------------------

def detect_fraud_risk(data):

    findings = []

    if data.get("duplicate_document"):

        add_finding(
            findings,
            "HIGH",
            "Duplicate Document Indicator",
            "A duplicate document indicator was supplied.",
            25
        )

    if data.get("hash_mismatch"):

        add_finding(
            findings,
            "HIGH",
            "Hash Mismatch",
            "Current hash differs from the supplied reference hash.",
            35
        )

    if data.get("missing_required_fields"):

        add_finding(
            findings,
            "MEDIUM",
            "Missing Information",
            "One or more required fields are missing.",
            10
        )

    if data.get("unusual_activity"):

        add_finding(
            findings,
            "MEDIUM",
            "Unusual Activity Indicator",
            "Activity requires manual review.",
            15
        )

    findings = deduplicate_findings(findings)

    score = calculate_risk(findings)

    if not findings:

        add_finding(
            findings,
            "INFO",
            "No Configured Risk Rule Triggered",
            "No configured risk indicator was detected.",
            0
        )

    return {
        "service": "Fraud Risk Detection",
        "risk_score": score,
        "status": get_risk_status(score),
        "findings": findings
    }


# --------------------------------------------------
# EVIDENCE INTEGRITY DETECTION
# --------------------------------------------------

def detect_evidence(filepath, expected_hash=None):

    result = detect_document(filepath)

    findings = list(result["findings"])
    actual_hash = result["sha256"]

    if expected_hash:

        expected_hash = str(expected_hash).strip().lower()

        if actual_hash.lower() != expected_hash:

            add_finding(
                findings,
                "HIGH",
                "Evidence Hash Mismatch",
                "Uploaded evidence differs from the supplied reference hash.",
                40
            )

        else:

            add_finding(
                findings,
                "INFO",
                "Evidence Hash Match",
                "Uploaded evidence matches the supplied reference hash.",
                0
            )

    findings = deduplicate_findings(findings)
    score = calculate_risk(findings)

    result["service"] = "Evidence Integrity Detection"
    result["findings"] = findings
    result["risk_score"] = score
    result["status"] = get_risk_status(score)

    return result


# --------------------------------------------------
# ACTIVITY ANOMALY DETECTION
# --------------------------------------------------

def detect_activity(events):

    findings = []
    counts = {}

    for event in events:

        actor = str(
            event.get("actor") or "UNKNOWN"
        )

        counts[actor] = counts.get(actor, 0) + 1

    for actor, count in counts.items():

        if count > 100:

            add_finding(
                findings,
                "MEDIUM",
                "High Activity Volume",
                f"{actor} has {count} supplied events.",
                15
            )

    if not findings:

        add_finding(
            findings,
            "INFO",
            "Activity Rule Check Completed",
            "No configured high-volume activity rule triggered.",
            0
        )

    return {
        "service": "User Activity Detection",
        "risk_score": calculate_risk(findings),
        "status": get_risk_status(calculate_risk(findings)),
        "findings": findings
    }


# --------------------------------------------------
# WORKFLOW ANOMALY DETECTION
# --------------------------------------------------

def detect_workflow(case_data):

    findings = []

    if not case_data:

        add_finding(
            findings,
            "INFO",
            "No Case Data",
            "No workflow record was supplied.",
            0
        )

        return {
            "service": "Workflow Detection",
            "risk_score": 0,
            "status": "LOW INDICATOR SCORE",
            "findings": findings
        }

    current_role = case_data.get("current_role")
    status = case_data.get("status")

    if not current_role:

        add_finding(
            findings,
            "MEDIUM",
            "Missing Workflow Role",
            "Current workflow role is missing.",
            15
        )

    if status and str(status).upper() == "OVERDUE":

        add_finding(
            findings,
            "MEDIUM",
            "Overdue Case Indicator",
            "Case is marked overdue and requires review.",
            10
        )

    if not findings:

        add_finding(
            findings,
            "INFO",
            "Workflow Checks Completed",
            "No configured workflow rule triggered.",
            0
        )

    return {
        "service": "Workflow Detection",
        "risk_score": calculate_risk(findings),
        "status": get_risk_status(calculate_risk(findings)),
        "findings": findings
    }


# --------------------------------------------------
# AUDIT LOG DETECTION
# --------------------------------------------------

def detect_audit_logs(logs):

    findings = []

    if not logs:

        add_finding(
            findings,
            "INFO",
            "No Audit Data",
            "No audit rows were supplied for analysis.",
            0
        )

    for item in logs:

        if not item.get("actor"):

            add_finding(
                findings,
                "MEDIUM",
                "Missing Actor",
                "An audit event has no actor value.",
                15
            )

        if not item.get("action"):

            add_finding(
                findings,
                "MEDIUM",
                "Missing Action",
                "An audit event has no action value.",
                10
            )

    findings = deduplicate_findings(findings)

    return {
        "service": "Audit Detection",
        "risk_score": calculate_risk(findings),
        "status": get_risk_status(calculate_risk(findings)),
        "findings": findings
    }


# --------------------------------------------------
# LEDGER VERIFICATION HELPERS
# --------------------------------------------------

def _ledger_result_is_valid(result):

    """
    Safely interpret the result returned by database.verify_ledger_chain.

    Supports string, dictionary and tuple-style results.
    Unknown result formats are treated as unverified.
    """

    if isinstance(result, bool):
        return result

    if isinstance(result, dict):

        for key in (
            "verified",
            "valid",
            "is_valid",
            "chain_valid"
        ):

            if key in result:
                return result[key] is True

        text_value = " ".join(
            str(value)
            for value in result.values()
        )

    elif isinstance(result, (tuple, list)):

        if result and isinstance(result[0], bool):
            return result[0]

        text_value = " ".join(
            str(value)
            for value in result
        )

    else:
        text_value = str(result)

    normalized = re.sub(
        r"[^A-Z0-9 ]",
        " ",
        text_value.upper()
    )

    normalized = " ".join(normalized.split())

    failure_markers = (
        "BROKEN",
        "MISMATCH",
        "INVALID",
        "FAILED",
        "FAILURE",
        "NOT VERIFIED",
        "NOT VALID",
        "UNVERIFIED",
        "TAMPERED",
        "ERROR",
        "CHAIN ERROR",
        "HASH ERROR"
    )

    if any(
        marker in normalized
        for marker in failure_markers
    ):
        return False

    success_markers = (
        "CHAIN VERIFIED",
        "LEDGER VERIFIED",
        "LEDGER VALID",
        "VERIFICATION SUCCESSFUL",
        "VERIFIED SUCCESSFULLY"
    )

    return any(
        marker in normalized
        for marker in success_markers
    )


# --------------------------------------------------
# BLOCKCHAIN LEDGER DETECTION
# --------------------------------------------------

def detect_ledger():

    try:

        from database import verify_ledger_chain

        result = verify_ledger_chain()

        is_verified = _ledger_result_is_valid(result)

        result_text = (
            json.dumps(result, ensure_ascii=False, default=str)
            if isinstance(result, (dict, list, tuple))
            else str(result)
        )

        if is_verified:

            level = "INFO"
            title = "Ledger Chain Verified"
            points = 0
            status = "VERIFIED"

        else:

            level = "HIGH"
            title = "Ledger Integrity Warning"
            points = 90
            status = "WARNING"

        findings = []

        add_finding(
            findings,
            level,
            title,
            result_text,
            points
        )

        return {
            "service": "Blockchain Ledger Detection",
            "status": status,
            "ledger_result": result_text,
            "risk_score": calculate_risk(findings),
            "findings": findings
        }

    except Exception as exc:

        findings = []

        add_finding(
            findings,
            "ERROR",
            "Ledger Verification Failed",
            str(exc),
            90
        )

        return {
            "service": "Blockchain Ledger Detection",
            "status": "ERROR",
            "risk_score": 90,
            "findings": findings
        }


# --------------------------------------------------
# AI / MACHINE LEARNING STATUS
# --------------------------------------------------

def ml_model_status():

    return {
        "status": "NOT TRAINED",
        "message": (
            "No validated training dataset or trained model "
            "is configured. Rule-based checks are active. "
            "ML predictions are not currently available."
        )
    }


# --------------------------------------------------
# CENTRAL RISK CALCULATION
# --------------------------------------------------

def calculate_risk(findings):

    unique_findings = deduplicate_findings(findings)

    score = sum(
        max(0, int(item.get("points", 0)))
        for item in unique_findings
    )

    return min(100, score)


# --------------------------------------------------
# CENTRAL DETECTION RESULT
# --------------------------------------------------

def save_detection_result(
    result,
    generated_by="SYSTEM"
):

    init_detection_db()

    findings = deduplicate_findings(
        result.get("findings", [])
    )

    score = result.get(
        "risk_score",
        calculate_risk(findings)
    )

    score = max(0, min(100, int(score)))

    status = get_risk_status(score)

    # Preserve an explicit operational error status

    if result.get("status") == "ERROR":
        status = "VERIFICATION ERROR"

    with sqlite3.connect(DB_PATH) as con:

        con.execute("""
            INSERT INTO detection_findings
            (
                service,
                filename,
                sha256,
                risk_score,
                status,
                findings,
                generated_by,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            result.get("service", "GENERAL"),
            result.get("filename", ""),
            result.get("sha256", ""),
            score,
            status,
            json.dumps(
                findings,
                ensure_ascii=False,
                default=str
            ),
            generated_by,
            current_time()
        ))

        con.commit()

    return status


# --------------------------------------------------
# DETECTION HISTORY
# --------------------------------------------------

def get_detection_history():

    init_detection_db()

    with sqlite3.connect(DB_PATH) as con:

        con.row_factory = sqlite3.Row

        rows = con.execute("""
            SELECT *
            FROM detection_findings
            ORDER BY id DESC
        """).fetchall()

    return [dict(row) for row in rows]


# --------------------------------------------------
# END OF DETECTION ENGINE
# --------------------------------------------------

init_detection_db()
