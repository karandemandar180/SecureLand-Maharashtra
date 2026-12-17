
"""
SECURELAND MAHARASHTRA
Premium Individual Citizen Portal
8 Integrated Modules
Existing SQLite Database + Government Workflow Preserved
"""

import os
import re
import uuid
import sqlite3
import html
from pathlib import Path
from datetime import datetime, timezone

import streamlit as st
from database import get_db_path, CITIZEN_UPLOAD_DIR
from government_workflow import register_citizen_case


UPLOAD_DIR = CITIZEN_UPLOAD_DIR

ALLOWED_EXTENSIONS = {
    "pdf", "jpg", "jpeg", "png", "doc", "docx"
}

MAX_UPLOAD_SIZE = 10 * 1024 * 1024


# =====================================================
# DATABASE
# =====================================================

def connect():
    conn = sqlite3.connect(get_db_path(), timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def now():
    return datetime.now(timezone.utc).isoformat()


def init_citizen_portal():

    with connect() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS citizen_profiles (
                user_id TEXT PRIMARY KEY,
                phone TEXT DEFAULT '',
                email TEXT DEFAULT '',
                address TEXT DEFAULT '',
                updated_at TEXT NOT NULL,
                FOREIGN KEY(user_id)
                    REFERENCES citizen_users(user_id)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS citizen_land_links (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                land_record_id INTEGER NOT NULL,
                verified_by TEXT NOT NULL,
                verified_at TEXT NOT NULL,
                UNIQUE(user_id, land_record_id),
                FOREIGN KEY(user_id)
                    REFERENCES citizen_users(user_id)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS citizen_applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                application_no TEXT NOT NULL UNIQUE,
                user_id TEXT NOT NULL,
                application_type TEXT NOT NULL,
                district TEXT DEFAULT '',
                taluka TEXT DEFAULT '',
                village TEXT DEFAULT '',
                survey_no TEXT DEFAULT '',
                description TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Submitted',
                officer_remarks TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY(user_id)
                    REFERENCES citizen_users(user_id)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS citizen_complaints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                complaint_no TEXT NOT NULL UNIQUE,
                user_id TEXT NOT NULL,
                subject TEXT NOT NULL,
                description TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Submitted',
                officer_remarks TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id)
                    REFERENCES citizen_users(user_id)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS citizen_notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                title TEXT NOT NULL,
                message TEXT NOT NULL,
                is_read INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id)
                    REFERENCES citizen_users(user_id)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS citizen_documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_ref TEXT NOT NULL UNIQUE,
                user_id TEXT NOT NULL,
                original_name TEXT NOT NULL,
                stored_path TEXT NOT NULL,
                document_type TEXT DEFAULT '',
                uploaded_at TEXT NOT NULL,
                FOREIGN KEY(user_id)
                    REFERENCES citizen_users(user_id)
            )
        """)

        conn.commit()


# =====================================================
# PREMIUM UI THEME
# =====================================================

def apply_citizen_theme():

    st.html("""
    <style>

    .stApp {
        background: #F1F5FA;
    }

    [data-testid="stHeader"] {
        background: rgba(11,31,58,0.03);
    }

    [data-testid="stTabs"] button {
        color: #173B65;
        font-weight: 700;
    }

    [data-testid="stTabs"] button[aria-selected="true"] {
        color: #0B1F3A;
        border-bottom: 3px solid #D6A84F;
    }

    [data-testid="stMetric"] {
        background: linear-gradient(145deg,#FFFFFF,#F3F7FC);
        border: 1px solid #DCE5F0;
        border-top: 4px solid #D6A84F;
        border-radius: 14px;
        padding: 18px;
        box-shadow: 0 5px 18px rgba(11,31,58,.07);
    }

    [data-testid="stMetricLabel"] {
        color: #52657D;
        font-weight: 700;
    }

    [data-testid="stMetricValue"] {
        color: #0B1F3A;
        font-weight: 800;
    }

    .stButton > button {
        background: linear-gradient(120deg,#0B1F3A,#164E8A);
        color: white;
        border: 1px solid #D6A84F;
        border-radius: 10px;
        font-weight: 700;
    }

    .stButton > button:hover {
        background: #164E8A;
        color: white;
        border: 1px solid #D6A84F;
    }

    [data-testid="stDataFrame"] {
        border-radius: 12px;
        overflow: hidden;
    }

    </style>
    """)


# =====================================================
# REUSABLE PREMIUM COMPONENTS
# =====================================================

def render_citizen_header(display_name, username):

    safe_name = html.escape(str(display_name))
    safe_username = html.escape(str(username))

    st.html(f"""
    <div style="
        background:linear-gradient(125deg,#0B1F3A 0%,#164E8A 100%);
        padding:32px;
        border-radius:20px;
        color:#FFFFFF;
        margin-bottom:22px;
        border:1px solid #D6A84F;
        box-shadow:0 8px 28px rgba(11,31,58,.16);
    ">

        <div style="
            color:#D6A84F;
            font-size:12px;
            font-weight:800;
            letter-spacing:2px;
        ">
            MAHARASHTRA STATE INNOVATION EDITION
        </div>

        <div style="
            color:#FFFFFF;
            font-size:30px;
            font-weight:800;
            margin-top:12px;
        ">
            SecureLand Maharashtra
        </div>

        <div style="
            color:#E3ECF8;
            font-size:15px;
            margin-top:8px;
        ">
            Individual Citizen Digital Governance Portal
        </div>

        <div style="
            color:#D6A84F;
            font-size:14px;
            margin-top:18px;
            font-weight:700;
        ">
            Citizen Services | Land Records | Applications |
            Digital Trust
        </div>

    </div>

    <div style="
        background:#FFFFFF;
        padding:20px 24px;
        border-radius:14px;
        border-left:5px solid #D6A84F;
        margin-bottom:18px;
        box-shadow:0 4px 14px rgba(11,31,58,.06);
    ">

        <div style="
            color:#0B1F3A;
            font-size:20px;
            font-weight:800;
        ">
            Welcome, {safe_name}
        </div>

        <div style="
            color:#52657D;
            margin-top:7px;
            font-size:14px;
        ">
            Citizen Account | Username: {safe_username}
        </div>

    </div>
    """)


def render_section_header(title, subtitle):

    st.markdown(f"## {title}")
    st.caption(subtitle)
    st.divider()


def status_badge(status):

    status = str(status or "Submitted").strip()

    color_map = {
        "Submitted": "#2563EB",
        "Pending": "#D97706",
        "Approved": "#15803D",
        "Rejected": "#B91C1C",
        "Completed": "#15803D",
        "In Progress": "#7C3AED",
        "Under Review": "#D97706",
        "Closed": "#475569"
    }

    color = color_map.get(status, "#2563EB")
    safe_status = html.escape(status)

    st.html(f"""
    <span style="
        background:{color};
        color:#FFFFFF;
        padding:5px 12px;
        border-radius:20px;
        font-size:12px;
        font-weight:700;
    ">
        {safe_status}
    </span>
    """)


# =====================================================
# CITIZEN KPI SUMMARY
# =====================================================

def get_citizen_dashboard_summary(user_id):

    with connect() as conn:

        total_apps = conn.execute("""
            SELECT COUNT(*)
            FROM citizen_applications
            WHERE user_id = ?
        """, (user_id,)).fetchone()[0]

        approved_apps = conn.execute("""
            SELECT COUNT(*)
            FROM citizen_applications
            WHERE user_id = ?
            AND LOWER(TRIM(status)) = 'approved'
        """, (user_id,)).fetchone()[0]

        pending_apps = conn.execute("""
            SELECT COUNT(*)
            FROM citizen_applications
            WHERE user_id = ?
            AND LOWER(TRIM(status)) NOT IN (
                'approved','rejected','closed','completed'
            )
        """, (user_id,)).fetchone()[0]

        total_complaints = conn.execute("""
            SELECT COUNT(*)
            FROM citizen_complaints
            WHERE user_id = ?
        """, (user_id,)).fetchone()[0]

        total_documents = conn.execute("""
            SELECT COUNT(*)
            FROM citizen_documents
            WHERE user_id = ?
        """, (user_id,)).fetchone()[0]

        unread_notifications = conn.execute("""
            SELECT COUNT(*)
            FROM citizen_notifications
            WHERE user_id = ?
            AND is_read = 0
        """, (user_id,)).fetchone()[0]

    return {
        "total_applications": total_apps,
        "pending_applications": pending_apps,
        "approved_applications": approved_apps,
        "total_complaints": total_complaints,
        "uploaded_documents": total_documents,
        "unread_notifications": unread_notifications
    }


def render_citizen_dashboard_kpis(user_id):

    summary = get_citizen_dashboard_summary(user_id)

    st.subheader("📊 My Citizen Dashboard Overview")
    st.caption("माझा सेवा डॅशबोर्ड | My Citizen Services Overview")

    metrics = [
        ("Total Applications", summary["total_applications"]),
        ("Pending Applications", summary["pending_applications"]),
        ("Approved Applications", summary["approved_applications"]),
        ("Total Complaints", summary["total_complaints"]),
        ("Uploaded Documents", summary["uploaded_documents"]),
        ("Unread Notifications", summary["unread_notifications"])
    ]

    for start in range(0, len(metrics), 3):

        cols = st.columns(3)

        for col, item in zip(cols, metrics[start:start + 3]):

            with col:
                st.metric(item[0], item[1])

    st.divider()


# =====================================================
# APPLICATION AND COMPLAINT FUNCTIONS
# =====================================================

def add_application(
    user_id,
    application_type,
    district,
    taluka,
    village,
    survey_no,
    description,
    display_name="Citizen"
):

    app_no = "SL-CIT-" + uuid.uuid4().hex[:12].upper()

    with connect() as conn:

        conn.execute("""
            INSERT INTO citizen_applications (
                application_no, user_id, application_type,
                district, taluka, village, survey_no,
                description, status, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Submitted', ?, ?)
        """, (
            app_no,
            user_id,
            application_type,
            district,
            taluka,
            village,
            survey_no,
            description,
            now(),
            now()
        ))

    try:

        gov_case_id = register_citizen_case(
            citizen_application_no=app_no,
            user_id=user_id,
            applicant=display_name,
            case_type=application_type,
            district=district,
            taluka=taluka,
            village=village,
            survey_no=survey_no,
            description=description
        )

        return {
            "application_no": app_no,
            "gov_case_id": gov_case_id,
            "link_error": ""
        }

    except Exception as exc:

        return {
            "application_no": app_no,
            "gov_case_id": None,
            "link_error": str(exc)
        }


def add_complaint(user_id, subject, description):

    complaint_no = "SL-CMP-" + uuid.uuid4().hex[:12].upper()

    with connect() as conn:

        conn.execute("""
            INSERT INTO citizen_complaints (
                complaint_no, user_id, subject,
                description, status, created_at
            )
            VALUES (?, ?, ?, ?, 'Submitted', ?)
        """, (
            complaint_no,
            user_id,
            subject,
            description,
            now()
        ))

    return complaint_no


# =====================================================
# MAIN CITIZEN PORTAL
# =====================================================

def render_citizen_portal(user_id, username, display_name):

    init_citizen_portal()
    apply_citizen_theme()

    st.title("SecureLand Maharashtra")
    st.subheader("Individual Citizen Dashboard")

    if st.button("Logout", key="citizen_logout"):

        st.session_state["citizen_logged_in"] = False

        for key in (
            "citizen_user_id",
            "citizen_username",
            "citizen_display_name"
        ):
            st.session_state.pop(key, None)

        st.rerun()

    render_citizen_header(display_name, username)

    render_citizen_dashboard_kpis(user_id)

    tabs = st.tabs([
        "🏡 My Land Records",
        "📄 My Applications",
        "🔎 Application Tracking",
        "🌱 Mutation Status",
        "📢 My Complaints",
        "🔔 Notifications",
        "📤 Document Upload",
        "👤 Profile Management"
    ])

    # =================================================
    # 1. MY LAND RECORDS
    # =================================================

    with tabs[0]:

        render_section_header(
            "My Land Records",
            "माझे जमीन अभिलेख | My Verified Land Records"
        )

        with connect() as conn:

            records = conn.execute("""
                SELECT lr.id, lr.village, lr.owner,
                       lr.survey_no, lr.record_hash, lr.created_at
                FROM land_records lr
                INNER JOIN citizen_land_links cl
                    ON cl.land_record_id = lr.id
                WHERE cl.user_id = ?
                ORDER BY lr.id DESC
            """, (user_id,)).fetchall()

        if records:

            for record in records:

                with st.container(border=True):

                    st.subheader(
                        "🏡 Survey / Gat Number: "
                        + str(record["survey_no"])
                    )

                    col1, col2 = st.columns(2)

                    with col1:
                        st.write("Village:", record["village"])
                        st.write("Owner:", record["owner"])

                    with col2:
                        st.write("Record ID:", record["id"])
                        st.write("Created:", record["created_at"])

                    st.caption("Record Hash")
                    st.code(str(record["record_hash"]))

        else:

            st.info(
                "No verified land records are linked to your account yet. "
                "Contact the authorized Government Officer for verification."
            )

    # =================================================
    # 2. MY APPLICATIONS
    # =================================================

    with tabs[1]:

        render_section_header(
            "Submit New Application",
            "नवीन अर्ज | Submit a Land Records Service Application"
        )

        with st.container(border=True):

            app_type = st.selectbox(
                "Application Type",
                [
                    "Land Record Correction",
                    "7/12 Extract Request",
                    "8A Extract Request",
                    "Property Card Request",
                    "Mutation Application",
                    "Other"
                ]
            )

            district = st.text_input("District")
            taluka = st.text_input("Taluka")
            village = st.text_input("Village")
            survey_no = st.text_input("Survey / Gat Number")
            description = st.text_area("Application Details")

            if st.button("Submit Application", key="submit_citizen_app"):

                required_fields = {
                    "District": district,
                    "Taluka": taluka,
                    "Village": village,
                    "Application Details": description
                }

                missing = [
                    name for name, value in required_fields.items()
                    if not str(value).strip()
                ]

                if missing:

                    st.error("Please enter: " + ", ".join(missing))

                else:

                    result = add_application(
                        user_id,
                        app_type,
                        district.strip(),
                        taluka.strip(),
                        village.strip(),
                        survey_no.strip(),
                        description.strip(),
                        display_name=display_name
                    )

                    st.success(
                        "Application submitted: "
                        + result["application_no"]
                    )

                    if result["gov_case_id"]:

                        st.success(
                            "Government Workflow registration successful. "
                            "Application is now available in the Officer Dashboard."
                        )

                    else:

                        st.warning(
                            "Citizen application is saved, but Government "
                            "Workflow linking needs Admin attention. "
                            + result["link_error"]
                        )

        st.divider()
        st.subheader("My Submitted Applications")

        with connect() as conn:

            apps = conn.execute("""
                SELECT application_no, application_type,
                       village, survey_no, status, created_at
                FROM citizen_applications
                WHERE user_id = ?
                ORDER BY id DESC
            """, (user_id,)).fetchall()

        if apps:

            for app in apps:

                with st.container(border=True):

                    st.subheader(app["application_type"])

                    st.write("Application ID:", app["application_no"])

                    col1, col2 = st.columns(2)

                    with col1:
                        st.write("Village:", app["village"])
                        st.write("Survey Number:", app["survey_no"])

                    with col2:
                        st.write("Submitted:", app["created_at"])
                        status_badge(app["status"])

        else:

            st.info("No applications submitted yet.")

    # =================================================
    # 3. APPLICATION TRACKING
    # =================================================

    with tabs[2]:

        render_section_header(
            "Application Tracking",
            "अर्जाची स्थिती | Track Your Application"
        )

        with connect() as conn:

            apps = conn.execute("""
                SELECT application_no, application_type,
                       status, officer_remarks,
                       created_at, updated_at
                FROM citizen_applications
                WHERE user_id = ?
                ORDER BY id DESC
            """, (user_id,)).fetchall()

        if apps:

            for app in apps:

                with st.expander(
                    "🔎 " + app["application_no"]
                ):

                    st.subheader(app["application_type"])

                    status_badge(app["status"])

                    st.write("Submitted:", app["created_at"])
                    st.write("Last Updated:", app["updated_at"])

                    st.markdown("### Application Progress")

                    steps = [
                        "Submitted",
                        "Under Review",
                        "In Progress",
                        "Approved"
                    ]

                    current_status = str(app["status"]).strip()

                    if current_status in steps:

                        st.progress(
                            (steps.index(current_status) + 1) / len(steps)
                        )

                    else:

                        st.info(
                            "Current application status: "
                            + current_status
                        )

                    st.markdown("### Officer Remarks")

                    st.write(
                        app["officer_remarks"]
                        or "No officer remarks available yet."
                    )

        else:

            st.info("No application tracking records available.")

    # =================================================
    # 4. MUTATION STATUS
    # =================================================

    with tabs[3]:

        render_section_header(
            "Mutation Status",
            "फेरफार अर्ज स्थिती | Mutation Application Status"
        )

        with connect() as conn:

            mutations = conn.execute("""
                SELECT application_no, village, survey_no,
                       status, officer_remarks, created_at
                FROM citizen_applications
                WHERE user_id = ?
                AND application_type = 'Mutation Application'
                ORDER BY id DESC
            """, (user_id,)).fetchall()

        if mutations:

            for item in mutations:

                with st.container(border=True):

                    st.subheader("🌱 Mutation Application")

                    st.write("Application ID:", item["application_no"])
                    st.write("Village:", item["village"])
                    st.write("Survey Number:", item["survey_no"])

                    status_badge(item["status"])

                    st.write("Submitted:", item["created_at"])

                    st.caption("Officer Remarks")

                    st.write(
                        item["officer_remarks"]
                        or "Awaiting officer update."
                    )

        else:

            st.info("No mutation applications found.")

    # =================================================
    # 5. MY COMPLAINTS
    # =================================================

    with tabs[4]:

        render_section_header(
            "Citizen Complaint Centre",
            "नागरिक तक्रार केंद्र | Submit and Track Complaints"
        )

        with st.container(border=True):

            subject = st.text_input("Complaint Subject")
            complaint = st.text_area("Complaint Description")

            if st.button(
                "Submit Complaint",
                key="submit_citizen_complaint"
            ):

                if not subject.strip() or not complaint.strip():

                    st.error(
                        "Enter subject and complaint details."
                    )

                else:

                    number = add_complaint(
                        user_id,
                        subject.strip(),
                        complaint.strip()
                    )

                    st.success(
                        "Complaint registered: " + number
                    )

        st.divider()
        st.subheader("My Complaints")

        with connect() as conn:

            complaints = conn.execute("""
                SELECT complaint_no, subject,
                       status, officer_remarks, created_at
                FROM citizen_complaints
                WHERE user_id = ?
                ORDER BY id DESC
            """, (user_id,)).fetchall()

        if complaints:

            for item in complaints:

                with st.container(border=True):

                    st.subheader(item["subject"])

                    st.write("Complaint ID:", item["complaint_no"])

                    status_badge(item["status"])

                    st.write("Submitted:", item["created_at"])

                    st.caption("Officer Remarks")

                    st.write(
                        item["officer_remarks"]
                        or "No officer remarks available."
                    )

        else:

            st.info("No complaints registered.")

    # =================================================
    # 6. NOTIFICATIONS
    # =================================================

    with tabs[5]:

        render_section_header(
            "Notifications",
            "सूचना व संदेश | Citizen Notifications"
        )

        with connect() as conn:

            notifications = conn.execute("""
                SELECT id, title, message, is_read, created_at
                FROM citizen_notifications
                WHERE user_id = ?
                ORDER BY id DESC
            """, (user_id,)).fetchall()

        if notifications:

            for item in notifications:

                with st.container(border=True):

                    col1, col2 = st.columns([4, 1])

                    with col1:

                        st.subheader("🔔 " + item["title"])

                        st.write(item["message"])

                        st.caption(item["created_at"])

                    with col2:

                        if item["is_read"]:

                            st.success("Read")

                        else:

                            st.warning("Unread")

                            if st.button(
                                "Mark as Read",
                                key="read_" + str(item["id"])
                            ):

                                with connect() as conn:

                                    conn.execute("""
                                        UPDATE citizen_notifications
                                        SET is_read = 1
                                        WHERE id = ? AND user_id = ?
                                    """, (item["id"], user_id))

                                st.rerun()

        else:

            st.info("No notifications available.")

    # =================================================
    # 7. DOCUMENT UPLOAD
    # =================================================

    with tabs[6]:

        render_section_header(
            "Secure Document Upload",
            "कागदपत्र अपलोड | Upload Supporting Documents"
        )

        with st.container(border=True):

            uploaded = st.file_uploader(
                "Select Document",
                type=sorted(ALLOWED_EXTENSIONS)
            )

            doc_type = st.selectbox(
                "Document Type",
                [
                    "7/12 Extract",
                    "8A Extract",
                    "Property Card",
                    "Identity Document",
                    "Application Supporting Document",
                    "Other"
                ]
            )

            if uploaded is not None:

                st.write("Selected File:", uploaded.name)

                st.write(
                    "File Size:",
                    round(uploaded.size / 1024, 2),
                    "KB"
                )

                if uploaded.size > MAX_UPLOAD_SIZE:

                    st.error("Maximum file size is 10 MB.")

                elif st.button(
                    "Upload Document",
                    key="upload_citizen_document"
                ):

                    folder = UPLOAD_DIR / str(user_id)

                    folder.mkdir(
                        parents=True,
                        exist_ok=True
                    )

                    ext = Path(uploaded.name).suffix.lower()

                    if ext.lstrip(".") not in ALLOWED_EXTENSIONS:

                        st.error("File type not allowed.")

                    else:

                        doc_ref = str(uuid.uuid4())

                        stored = folder / (doc_ref + ext)

                        with open(stored, "xb") as file:

                            file.write(uploaded.getvalue())

                        with connect() as conn:

                            conn.execute("""
                                INSERT INTO citizen_documents (
                                    document_ref, user_id,
                                    original_name, stored_path,
                                    document_type, uploaded_at
                                )
                                VALUES (?, ?, ?, ?, ?, ?)
                            """, (
                                doc_ref,
                                user_id,
                                uploaded.name,
                                str(stored),
                                doc_type,
                                now()
                            ))

                        st.success(
                            "Document uploaded successfully."
                        )

        st.divider()
        st.subheader("My Uploaded Documents")

        with connect() as conn:

            docs = conn.execute("""
                SELECT document_ref, original_name,
                       document_type, uploaded_at
                FROM citizen_documents
                WHERE user_id = ?
                ORDER BY id DESC
            """, (user_id,)).fetchall()

        if docs:

            for doc in docs:

                with st.container(border=True):

                    st.subheader("📄 " + doc["original_name"])

                    st.write("Document Type:", doc["document_type"])

                    st.caption("Reference ID")

                    st.code(doc["document_ref"])

                    st.write("Uploaded:", doc["uploaded_at"])

        else:

            st.info("No uploaded documents.")

    # =================================================
    # 8. PROFILE MANAGEMENT
    # =================================================

    with tabs[7]:

        render_section_header(
            "Profile Management",
            "माझे प्रोफाइल | Manage Citizen Profile"
        )

        with connect() as conn:

            profile = conn.execute("""
                SELECT phone, email, address
                FROM citizen_profiles
                WHERE user_id = ?
            """, (user_id,)).fetchone()

        with st.container(border=True):

            st.subheader("Personal Information")

            phone = st.text_input(
                "Mobile Number",
                value=profile["phone"] if profile else ""
            )

            email = st.text_input(
                "Email",
                value=profile["email"] if profile else ""
            )

            address = st.text_area(
                "Address",
                value=profile["address"] if profile else ""
            )

            st.text_input(
                "Full Name",
                value=display_name,
                disabled=True
            )

            st.text_input(
                "Username",
                value=username,
                disabled=True
            )

            if st.button(
                "Save Profile",
                key="save_citizen_profile"
            ):

                with connect() as conn:

                    conn.execute("""
                        INSERT INTO citizen_profiles (
                            user_id, phone, email, address, updated_at
                        )
                        VALUES (?, ?, ?, ?, ?)
                        ON CONFLICT(user_id) DO UPDATE SET
                            phone = excluded.phone,
                            email = excluded.email,
                            address = excluded.address,
                            updated_at = excluded.updated_at
                    """, (
                        user_id,
                        phone,
                        email,
                        address,
                        now()
                    ))

                st.success("Profile saved successfully.")

    # =================================================
    # PREMIUM FOOTER
    # =================================================

    st.html("""
    <div style="
        margin-top:30px;
        padding:22px;
        background:#0B1F3A;
        color:#E3ECF8;
        border-radius:14px;
        border-top:3px solid #D6A84F;
        font-size:13px;
        text-align:center;
    ">
        SecureLand Maharashtra |
        State Innovation Demonstration Prototype
        <br><br>
        Not an official Government Land Record Service
        <br>
        Developed by CyberBridge Digital Solutions Pune
    </div>
    """)
