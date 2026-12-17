
"""Role-aware government case workflow for SecureLand demonstration prototype.

This is a configurable educational workflow, not a statutory mutation process.
"""
from pathlib import Path
import sqlite3
from datetime import datetime, timezone
from database import get_db_path

BASE = Path(__file__).resolve().parent
DB = Path(get_db_path())

ROLE_ORDER = [
    "Citizen",
    "Talathi",
    "Circle Officer",
    "Naib Tahsildar",
    "Tahsildar",
    "SDO",
    "Deputy Collector",
    "Additional Collector",
    "Collector",
    "Admin",
    "Auditor"
]

ROLE_LABELS = {
    "Citizen": "नागरिक",
    "Talathi": "तलाठी",
    "Circle Officer": "मंडळ अधिकारी",
    "Naib Tahsildar": "नायब तहसीलदार",
    "Tahsildar": "तहसीलदार",
    "SDO": "उपविभागीय अधिकारी",
    "Deputy Collector": "उपजिल्हाधिकारी",
    "Additional Collector": "अपर जिल्हाधिकारी",
    "Collector": "जिल्हाधिकारी",
    "Admin": "मुख्य प्रशासक (Super Admin)",
    "Auditor": "लेखापरीक्षक"
}

# Configurable demo route; not a statutory approval sequence.
NEXT_ROLE = {
    "Citizen": "Talathi",
    "Talathi": "Circle Officer",
    "Circle Officer": "Naib Tahsildar",
    "Naib Tahsildar": "Tahsildar",
    "Tahsildar": "SDO",
    "SDO": "Deputy Collector",
    "Deputy Collector": "Additional Collector",
    "Additional Collector": "Collector"
}

SENIOR_ROLES = (
    "Admin", "Auditor", "SDO", "Deputy Collector",
    "Additional Collector", "Collector"
)


def _conn():
    c = sqlite3.connect(DB, timeout=30)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA busy_timeout=30000")
    return c


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def init_government_workflow():
    with _conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS gov_cases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            application_no TEXT UNIQUE NOT NULL,
            case_type TEXT NOT NULL,
            applicant TEXT NOT NULL,
            contact_ref TEXT,
            district TEXT NOT NULL,
            taluka TEXT NOT NULL,
            village TEXT NOT NULL,
            survey_no TEXT,
            description TEXT,
            status TEXT NOT NULL,
            current_role TEXT NOT NULL,
            created_by TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            decision TEXT,
            closed_at TEXT
        );
        CREATE TABLE IF NOT EXISTS gov_case_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id INTEGER NOT NULL,
            actor_role TEXT NOT NULL,
            action TEXT NOT NULL,
            from_role TEXT,
            to_role TEXT,
            remarks TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY(case_id) REFERENCES gov_cases(id)
        );
        CREATE INDEX IF NOT EXISTS idx_gov_cases_role
        ON gov_cases(current_role);
        CREATE INDEX IF NOT EXISTS idx_gov_cases_geo
        ON gov_cases(district,taluka,village);

        CREATE TABLE IF NOT EXISTS citizen_gov_case_links (
            citizen_application_no TEXT PRIMARY KEY,
            gov_case_id INTEGER NOT NULL UNIQUE,
            user_id TEXT NOT NULL,
            linked_at TEXT NOT NULL,
            FOREIGN KEY(gov_case_id) REFERENCES gov_cases(id)
        );

        CREATE TABLE IF NOT EXISTS citizen_notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            is_read INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );
        """)


def create_case(case_type, applicant, district, taluka, village, actor_role,
                contact_ref="", survey_no="", description=""):
    if actor_role not in ("Citizen", "Admin", "Talathi"):
        raise PermissionError(
            "Only Citizen, Talathi or Super Admin can register a case."
        )

    if not all(str(x).strip() for x in (
        case_type, applicant, district, taluka, village
    )):
        raise ValueError(
            "Case type, applicant, district, taluka and village are required."
        )

    stamp = _now()

    with _conn() as c:
        cur = c.execute("""
            INSERT INTO gov_cases
            (application_no,case_type,applicant,contact_ref,district,
             taluka,village,survey_no,description,status,current_role,
             created_by,created_at,updated_at)
            VALUES ('PENDING',?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            case_type, applicant, contact_ref, district, taluka,
            village, survey_no, description, "Submitted",
            "Talathi", actor_role, stamp, stamp
        ))

        cid = cur.lastrowid
        appno = f"SL-{datetime.now().strftime('%Y%m%d')}-{cid:05d}"

        c.execute(
            "UPDATE gov_cases SET application_no=? WHERE id=?",
            (appno, cid)
        )

        c.execute("""
            INSERT INTO gov_case_events
            (case_id,actor_role,action,from_role,to_role,remarks,created_at)
            VALUES(?,?,?,?,?,?,?)
        """, (
            cid, actor_role, "SUBMITTED", actor_role,
            "Talathi", "Application registered", stamp
        ))

    return appno


def register_citizen_case(
    citizen_application_no,
    user_id,
    applicant,
    case_type,
    district,
    taluka,
    village,
    survey_no="",
    description=""
):
    """Create and link a Citizen Portal application to Government Workflow."""

    init_government_workflow()

    with _conn() as c:
        existing = c.execute(
            """
            SELECT gov_case_id
            FROM citizen_gov_case_links
            WHERE citizen_application_no=?
            """,
            (citizen_application_no,)
        ).fetchone()

    if existing:
        return existing["gov_case_id"]

    gov_application_no = create_case(
        case_type,
        applicant,
        district,
        taluka,
        village,
        "Citizen",
        user_id,
        survey_no,
        description
    )

    with _conn() as c:
        gov_case = c.execute(
            "SELECT id FROM gov_cases WHERE application_no=?",
            (gov_application_no,)
        ).fetchone()

        if not gov_case:
            raise RuntimeError("Government case registration failed.")

        c.execute(
            """
            INSERT INTO citizen_gov_case_links
            (citizen_application_no, gov_case_id, user_id, linked_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                citizen_application_no,
                gov_case["id"],
                user_id,
                _now()
            )
        )

    return gov_case["id"]


def list_cases(role, district=None, taluka=None, village=None,
               include_all=False):
    sql = "SELECT * FROM gov_cases WHERE 1=1"
    params = []

    if role == "Citizen":
        sql += " AND created_by='Citizen'"
    elif role not in ("Admin", "Auditor") and not include_all:
        sql += " AND current_role=?"
        params.append(role)

    if district:
        sql += " AND district=?"
        params.append(district)

    if taluka:
        sql += " AND taluka=?"
        params.append(taluka)

    if village:
        sql += " AND village=?"
        params.append(village)

    sql += " ORDER BY id DESC"

    with _conn() as c:
        return [
            dict(r) for r in c.execute(sql, params).fetchall()
        ]


def get_case(case_id):
    with _conn() as c:
        r = c.execute(
            "SELECT * FROM gov_cases WHERE id=?",
            (int(case_id),)
        ).fetchone()
        return dict(r) if r else None


def case_events(case_id):
    with _conn() as c:
        return [
            dict(r) for r in c.execute(
                "SELECT * FROM gov_case_events WHERE case_id=? ORDER BY id",
                (int(case_id),)
            ).fetchall()
        ]


def act_on_case(case_id, actor_role, action, remarks="",
                next_role=None, decision=None):
    item = get_case(case_id)

    if not item:
        raise ValueError("Application not found.")

    sdo_supervisory_access = (
        actor_role == "SDO"
        and item["current_role"] in ("SDO", "Deputy Collector")
    )
    if actor_role not in ("Admin", "Auditor") \
            and item["current_role"] != actor_role \
            and not sdo_supervisory_access:
        raise PermissionError(
            f"This application is currently assigned to "
            f"{item['current_role']}, not {actor_role}."
        )

    if actor_role == "Auditor":
        raise PermissionError("Auditor has read-only access.")

    stamp = _now()
    action = action.upper()

    if action == "FORWARD":
        target = next_role or NEXT_ROLE.get(actor_role)

        if target not in ROLE_ORDER or target in (
            "Citizen", "Admin", "Auditor"
        ):
            raise ValueError("Select a valid next government officer role.")

        new_status = f"Forwarded to {target}"
        closed_at = None

    elif action == "RETURN":
        target = "Talathi"
        new_status = "Returned for clarification"
        closed_at = None

    elif action == "CLOSE":
        target = actor_role
        new_status = "Closed"
        closed_at = stamp

    elif action == "DECIDE":
        target = actor_role

        if not decision or not str(decision).strip():
            raise ValueError("Enter the decision/decision note.")

        new_status = "Decision recorded"
        closed_at = None

    else:
        raise ValueError("Unsupported workflow action.")

    with _conn() as c:
        c.execute("""
            UPDATE gov_cases
            SET current_role=?,status=?,updated_at=?,
                decision=COALESCE(?,decision),closed_at=?
            WHERE id=?
        """, (
            target, new_status, stamp, decision,
            closed_at, int(case_id)
        ))

        c.execute("""
            INSERT INTO gov_case_events
            (case_id,actor_role,action,from_role,to_role,remarks,created_at)
            VALUES(?,?,?,?,?,?,?)
        """, (
            int(case_id), actor_role, action,
            item["current_role"], target, remarks, stamp
        ))

        # Synchronize linked Citizen Portal application.
        link = c.execute("""
            SELECT citizen_application_no, user_id
            FROM citizen_gov_case_links
            WHERE gov_case_id=?
        """, (int(case_id),)).fetchone()

        if link:
            citizen_no = link["citizen_application_no"]
            user_id = link["user_id"]

            citizen_remarks = (
                str(decision).strip()
                if decision and str(decision).strip()
                else str(remarks or "").strip()
            )

            c.execute("""
                UPDATE citizen_applications
                SET status=?,
                    officer_remarks=?,
                    updated_at=?
                WHERE application_no=?
            """, (
                new_status,
                citizen_remarks,
                stamp,
                citizen_no
            ))

            notification_message = (
                f"Application {citizen_no}: {new_status}. "
                f"Officer: {actor_role}. "
                f"Remarks: {citizen_remarks or 'No additional remarks.'}"
            )

            c.execute("""
                INSERT INTO citizen_notifications
                (user_id, title, message, is_read, created_at)
                VALUES (?, ?, ?, 0, ?)
            """, (
                user_id,
                "Application Status Updated",
                notification_message,
                stamp
            ))

    return new_status


def workflow_summary(role):
    with _conn() as c:
        if role in SENIOR_ROLES:
            rows = c.execute("""
                SELECT status,COUNT(*) n
                FROM gov_cases GROUP BY status
            """).fetchall()
        else:
            rows = c.execute("""
                SELECT status,COUNT(*) AS n 
                FROM gov_cases
                WHERE current_role=?
                GROUP BY status
            """, (role,)).fetchall()

        return {r["status"]: r["n"] for r in rows}
