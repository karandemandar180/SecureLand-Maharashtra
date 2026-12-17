
import os
import io
import hmac
from datetime import datetime
from xml.sax.saxutils import escape
 
import pandas as pd
import streamlit as st
 
from database import *
 
from citizen_portal import render_citizen_portal
from dashboard_ui import render_premium_dashboard
 
from citizen_auth import (
    init_citizen_auth,
    register_citizen,
    authenticate_citizen,
    get_citizen_account_count
)
 
from report_management import (
    get_report_catalog,
    generate_report,
    export_csv,
    export_excel,
    export_pdf
)
from forensics import run_applicable_tools, tool_availability
from government_workflow import (
    init_government_workflow,
    create_case,
    list_cases,
    get_case,
    case_events,
    act_on_case,
    workflow_summary,
    ROLE_LABELS,
    ROLE_ORDER,
    NEXT_ROLE
)
 
from detection_engine import (
    init_detection_db,
    detect_document,
    detect_land_record,
    detect_fraud_risk,
    detect_evidence,
    compare_files,
    detect_workflow,
    detect_ledger,
    ml_model_status,
    save_detection_result,
    get_detection_history
)
 
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
 
 
# ============================================================
# 1. INITIALIZATION
# ============================================================
 
st.set_page_config(
    page_title="SecureLand | State Innovation Edition",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded"
)
 
from ui_theme import apply_secureland_theme
apply_secureland_theme()
 
try:
    init_db()
    init_new_modules()
    init_government_workflow()
    init_detection_db()
    init_citizen_auth()
except Exception as e:
    st.error(f"Database initialization failed: {e}")
    st.stop()
 
 
# SECURELAND_CITIZEN_PORTAL_INTEGRATED
 
# Individual Citizen Dashboard: all eight modules
if st.session_state.get("citizen_logged_in", False):
    render_citizen_portal(
        user_id=st.session_state.get("citizen_user_id"),
        username=st.session_state.get("citizen_username", ""),
        display_name=st.session_state.get("citizen_display_name", "Citizen")
    )
    st.stop()
 
 
# Citizen login and registration screen
if not st.session_state.get("logged", False):
 
    login_type = st.radio(
        "Select Login Type",
        [
            "Government / Officer Login",
            "Individual Citizen Login"
        ],
        horizontal=True,
        key="secureland_login_type"
    )
 
    if login_type == "Individual Citizen Login":
 
        st.title("SecureLand Maharashtra")
        st.header("Citizen Portal")
 
        action = st.radio(
            "Choose Action",
            ["Login", "New Registration"],
            horizontal=True
        )
 
        if action == "New Registration":
 
            st.subheader("Create Citizen Account")
 
            name = st.text_input("Full Name")
            username = st.text_input("Choose Username")
            password = st.text_input(
                "Create Password",
                type="password"
            )
            confirm = st.text_input(
                "Confirm Password",
                type="password"
            )
 
            st.caption(
                "Password must contain at least 12 characters, "
                "uppercase, lowercase, number and special character."
            )
 
            if st.button("Register Citizen Account"):
 
                if password != confirm:
                    st.error("Passwords do not match.")
 
                else:
                    result = register_citizen(
                        username,
                        name,
                        password
                    )
 
                    if result["success"]:
                        st.success(result["message"])
                        st.info("Now select Login to sign in.")
                    else:
                        st.error(result["message"])
 
        else:
 
            st.subheader("Citizen Login")
 
            username = st.text_input("Username")
            password = st.text_input(
                "Password",
                type="password"
            )
 
            if st.button("Login as Citizen"):
 
                result = authenticate_citizen(
                    username,
                    password
                )
 
                if result["success"]:
 
                    st.session_state.citizen_logged_in = True
                    st.session_state.citizen_user_id = result["user_id"]
                    st.session_state.citizen_username = result["username"]
                    st.session_state.citizen_display_name = result["display_name"]
 
                    st.rerun()
 
                else:
                    st.error(result["message"])
 
            st.caption(
                "Individual Citizen Login | SecureLand Maharashtra"
            )
 
            st.stop()
 
        st.stop()
 
 
APP_DIR = os.path.dirname(os.path.abspath(__file__))
 
LOGO_CANDIDATES = [
    os.path.join(APP_DIR, "cyberbridge_logo.png"),
    os.path.join(APP_DIR, "assets", "cyberbridge_logo.png")
]
 
LOGO_PATH = next(
    (p for p in LOGO_CANDIDATES if os.path.isfile(p)),
    LOGO_CANDIDATES[0]
)
 
 
# ============================================================
# 2. HELPER FUNCTIONS
# ============================================================
 
def safe_dataframe(data):
    if isinstance(data, pd.DataFrame):
        df = data.copy()
    else:
        df = pd.DataFrame(data)
 
    if "Available" in df.columns:
        df["Available"] = df["Available"].astype(str)
 
    return df
 
 
def show_df(data):
    df = safe_dataframe(data)
 
    if df.empty:
        st.info("No records available.")
    else:
        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )
 
 
def audit(actor, action, details=""):
    try:
        add_audit(str(actor), str(action), str(details))
    except Exception as exc:
        st.warning(f"Audit warning: {exc}")
 
 
def create_secureland_pdf(title, content):
    buffer = io.BytesIO()
 
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )
 
    styles = getSampleStyleSheet()
 
    story = [
        Paragraph(
            "CyberBridge Digital Solutions Pune",
            styles["Title"]
        ),
        Paragraph(
            "Bridging Technology, Security &amp; Digital Trust",
            styles["Normal"]
        ),
        Spacer(1, 0.2 * inch),
        Paragraph(escape(str(title)), styles["Heading1"]),
        Spacer(1, 0.15 * inch),
        Paragraph(
            "Mobile: 9423174649 | Email: cyberbridgedigital@gmail.com",
            styles["Normal"]
        ),
        Spacer(1, 0.2 * inch)
    ]
 
    for line in str(content).splitlines():
        story.append(
            Paragraph(
                escape(line) if line else "&nbsp;",
                styles["Normal"]
            )
        )
        story.append(Spacer(1, 5))
 
    story.append(
        Paragraph(
            "Generated by SecureLand Prototype. "
            "This is not a government-certified or independent forensic opinion.",
            styles["Italic"]
        )
    )
 
    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()
 
 
def run_and_save_forensics(evidence_id, actor):
    results = run_applicable_tools(evidence_id)
 
    for result in results:
        try:
            save_tool_result(
                evidence_id,
                result.get("tool", "Unknown"),
                result.get("status", "UNKNOWN"),
                result.get("output", ""),
                actor
            )
        except Exception as exc:
            st.warning(f"Unable to save forensic result: {exc}")
 
    return results
 
 
# ============================================================
# 3. BRANDING
# ============================================================
 
brand_col, title_col = st.columns([1, 4])
 
with brand_col:
    if os.path.isfile(LOGO_PATH):
        st.image(LOGO_PATH, width=150)
 
with title_col:
    st.title("🏛️ SecureLand")
    st.subheader("Land Records + Digital Forensics")
    st.caption(
        "State Innovation Edition | Educational Prototype"
    )
    st.caption(
        "Not an official government system."
    )
    st.caption(
        "Developed by CyberBridge Digital Solutions Pune"
    )
 
 
# ============================================================
# 4. PASSWORD CONFIGURATION
# ============================================================
 
def get_configured_password(secret_name):
    value = None
 
    try:
        value = st.secrets.get(secret_name)
    except Exception:
        pass
 
    if not value:
        value = os.getenv(secret_name)
 
    return str(value).strip() if value else ""
 
 
def is_strong_password(password):
    return (
        len(password) >= 12
        and any(c.isupper() for c in password)
        and any(c.islower() for c in password)
        and any(c.isdigit() for c in password)
        and any(not c.isalnum() for c in password)
    )
 
 
ROLE_SECRET_KEYS = {
    "Admin": "SECURELAND_ADMIN_PASSWORD",
    "Citizen": "SECURELAND_CITIZEN_PASSWORD",
    "Talathi": "SECURELAND_TALATHI_PASSWORD",
    "Circle Officer": "SECURELAND_CIRCLE_OFFICER_PASSWORD",
    "Naib Tahsildar": "SECURELAND_NAIB_TAHSILDAR_PASSWORD",
    "Tahsildar": "SECURELAND_TAHSILDAR_PASSWORD",
    "SDO": "SECURELAND_SDO_PASSWORD",
    "Deputy Collector": "SECURELAND_DEPUTY_COLLECTOR_PASSWORD",
    "Additional Collector": "SECURELAND_ADDITIONAL_COLLECTOR_PASSWORD",
    "Collector": "SECURELAND_COLLECTOR_PASSWORD",
    "Auditor": "SECURELAND_AUDITOR_PASSWORD"
}
 
PASSWORDS = {
    role: get_configured_password(key)
    for role, key in ROLE_SECRET_KEYS.items()
}
 
REQUIRED_BASE_ROLES = (
    "Admin",
    "Talathi",
    "Citizen"
)
 
missing_roles = [
    r for r in REQUIRED_BASE_ROLES
    if not PASSWORDS.get(r)
]
 
weak_roles = [
    r for r, p in PASSWORDS.items()
    if p and not is_strong_password(p)
]
 
if missing_roles or weak_roles:
    st.error("SecureLand login configuration is incomplete.")
 
    if missing_roles:
        st.warning(
            "Password missing: " + ", ".join(missing_roles)
        )
 
    if weak_roles:
        st.warning(
            "Weak password: " + ", ".join(weak_roles)
        )
 
    st.info(
        "Configure strong passwords in "
        ".streamlit/secrets.toml or environment variables."
    )
    st.stop()
 
 
# ============================================================
# 5. LOGIN AND ROLE MANAGEMENT
# ============================================================
 
if "logged" not in st.session_state:
    st.session_state.logged = False
 
if "role" not in st.session_state:
    st.session_state.role = None
 
st.sidebar.title("🏛️ SecureLand Login")
 
available_roles = [
    r for r in ROLE_ORDER
    if PASSWORDS.get(r)
]
 
selected_role = st.sidebar.selectbox(
    "Select Government Role",
    available_roles,
    format_func=lambda r: (
        f"{ROLE_LABELS.get(r, r)} ({r})"
    )
)
 
password = st.sidebar.text_input(
    "Password",
    type="password",
    key="login_password"
)
 
if st.sidebar.button("Login", use_container_width=True):
    if hmac.compare_digest(
        password.strip(),
        PASSWORDS[selected_role].strip()
    ):
        st.session_state.logged = True
        st.session_state.role = selected_role
 
        audit(
            selected_role,
            "LOGIN",
            "Successful demo login"
        )
 
        st.rerun()
    else:
        st.sidebar.error("Incorrect password")
 
 
if st.sidebar.button("Logout", use_container_width=True):
    old_role = st.session_state.get("role") or "Unknown"
 
    if st.session_state.logged:
        audit(old_role, "LOGOUT", "User logged out")
 
    st.session_state.logged = False
    st.session_state.role = None
    st.session_state.pop("login_password", None)
 
    st.rerun()
 
 
if not st.session_state.logged:
    st.info(
        "Please log in using your configured role password."
    )
    st.sidebar.caption(
        "Demo prototype. Do not upload confidential citizen data."
    )
    st.stop()
 
 
role = st.session_state.role
 
st.success(
    f"Logged in as: {ROLE_LABELS.get(role, role)} ({role})"
)
 
 
# ============================================================
# 6. APPLICATION MAIN TABS
# ============================================================
 
tabs = st.tabs([
    "📊 Dashboard",
    "🏛️ Government Workflow",
    "🌍 Land Records",
    "📁 Evidence Intake",
    "🔐 Evidence Integrity",
    "🔗 Chain of Custody",
    "🧪 Forensic Tools",
    "📑 Reports & Audit",
    "🛡️ Land Integrity",
    "⚠️ Fraud Risk",
    "⛓️ Blockchain Ledger",
    "🧠 Detection Center"
])
 
(
    t_dashboard,
    t_government,
    t_land,
    t_intake,
    t_integrity,
    t_custody,
    t_tools,
    t_reports,
    t_land_integrity,
    t_fraud,
    t_ledger,
    t_detection
) = tabs
 
 
# ============================================================
# 7. PREMIUM DASHBOARD
 
with t_dashboard:
    try:
        summary = get_dashboard_summary()
        workflow_counts = workflow_summary(role)
 
        render_premium_dashboard(
            role,
            ROLE_LABELS.get(role, role),
            summary,
            workflow_counts
        )
 
    except Exception as exc:
        st.error(f"Dashboard error: {exc}")
 
    if st.button("Refresh Dashboard"):
        st.rerun()
 
 
# 8. GOVERNMENT WORKFLOW / OFFICER DASHBOARDS
# ============================================================
 
with t_government:
    st.header("Government Workflow & Officer Dashboard")
 
    st.caption(
        "District → Subdivision → Taluka → Circle → Village "
        "| Configurable demonstration workflow"
    )
 
    summary = workflow_summary(role)
 
    metrics = st.columns(4)
 
    metrics[0].metric("My Queue", sum(summary.values()))
    metrics[1].metric("Submitted", summary.get("Submitted", 0))
    metrics[2].metric(
        "Decision Recorded",
        summary.get("Decision recorded", 0)
    )
    metrics[3].metric("Closed", summary.get("Closed", 0))
 
    if role in ("Citizen", "Talathi", "Admin"):
        with st.expander(
            "Register New Application",
            expanded=(role == "Citizen")
        ):
            with st.form("gov_case_form"):
                case_type = st.selectbox(
                    "Application Type",
                    [
                        "Mutation / फेरफार",
                        "7/12 Correction",
                        "8A Record Request",
                        "Property Card",
                        "Land Dispute",
                        "Encroachment Complaint",
                        "Other"
                    ]
                )
 
                applicant = st.text_input("Applicant / अर्जदार")
                district = st.text_input(
                    "District / जिल्हा",
                    value="Satara"
                )
                taluka = st.text_input("Taluka / तालुका")
                village = st.text_input("Village / गाव")
                survey_no = st.text_input("Survey / Gat Number")
                contact_ref = st.text_input(
                    "Contact / Reference (optional)"
                )
                description = st.text_area(
                    "Application Details / अर्जाचा तपशील"
                )
 
                submitted = st.form_submit_button(
                    "Submit Application"
                )
 
            if submitted:
                try:
                    app_no = create_case(
                        case_type,
                        applicant,
                        district,
                        taluka,
                        village,
                        role,
                        contact_ref,
                        survey_no,
                        description
                    )
 
                    audit(
                        role,
                        "GOV_CASE_SUBMITTED",
                        app_no
                    )
 
                    st.success(
                        f"Application registered: {app_no}"
                    )
                    st.rerun()
 
                except Exception as exc:
                    st.error(str(exc))
 
    st.subheader(
        f"{ROLE_LABELS.get(role, role)} – Work Queue"
    )
 
    if role == "Citizen":
        cases = list_cases(role)
 
    elif role in (
        "Admin",
        "Auditor",
        "Collector",
        "Additional Collector",
        "Deputy Collector",
        "SDO"
    ):
        cases = list_cases(role, include_all=True)
 
    else:
        cases = list_cases(role)
 
    if cases:
        st.dataframe(
            pd.DataFrame(cases),
            use_container_width=True,
            hide_index=True
        )
 
        selectable = {
            (
                f"{x['application_no']} | "
                f"{x['applicant']} | {x['status']}"
            ): x["id"]
            for x in cases
        }
 
        selected_case = st.selectbox(
            "Open Application",
            list(selectable.keys()),
            key="gov_selected_case"
        )
 
        case_id = selectable[selected_case]
        case = get_case(case_id)
 
        if case:
            st.write({
                k: case[k]
                for k in (
                    "application_no",
                    "case_type",
                    "applicant",
                    "district",
                    "taluka",
                    "village",
                    "survey_no",
                    "description",
                    "status",
                    "current_role",
                    "decision"
                )
            })
 
            if (
                role not in ("Citizen", "Auditor")
                and (
                    role == "Admin"
                    or case["current_role"] == role
                    or (role == "SDO" and case["current_role"] == "Deputy Collector")
                )
            ):
                with st.form("gov_action_form"):
                    action = st.selectbox(
                        "Action",
                        ["FORWARD", "RETURN", "DECIDE", "CLOSE"]
                    )
 
                    default_next = (
                        "Additional Collector"
                        if role == "SDO" and case["current_role"] == "Deputy Collector"
                        else NEXT_ROLE.get(role, "Collector")
                    )
 
                    valid_targets = [
                        r for r in ROLE_ORDER
                        if r not in (
                            "Citizen",
                            "Admin",
                            "Auditor"
                        )
                    ]
 
                    next_role = st.selectbox(
                        "Forward To",
                        valid_targets,
                        index=(
                            valid_targets.index(default_next)
                            if default_next in valid_targets
                            else 0
                        )
                    )
 
                    decision = st.text_area(
                        "Decision Note (required for DECIDE)"
                    )
 
                    remarks = st.text_area("Officer Remarks")
 
                    do_action = st.form_submit_button(
                        "Apply Workflow Action"
                    )
 
                if do_action:
                    try:
                        new_status = act_on_case(
                            case_id,
                            role,
                            action,
                            remarks,
                            next_role,
                            decision if action == "DECIDE" else None
                        )
 
                        audit(
                            role,
                            "GOV_CASE_" + action,
                            f"{case['application_no']} -> {new_status}"
                        )
 
                        st.success(
                            f"Workflow updated: {new_status}"
                        )
                        st.rerun()
 
                    except Exception as exc:
                        st.error(str(exc))
 
            elif role not in ("Citizen", "Auditor"):
                st.info(
                    f"This application is assigned to "
                    f"{case['current_role']}. "
                    "It is visible for monitoring but cannot be "
                    "actioned by this role."
                )
 
            st.subheader("Application History / Audit Trail")
 
            show_df(
                pd.DataFrame(case_events(case_id))
            )
 
    else:
        st.info(
            "No applications in this role's queue yet. "
            "Register a synthetic demo application to test the workflow."
        )
 
    if role in (
        "Collector",
        "Additional Collector",
        "Deputy Collector",
        "SDO",
        "Admin",
        "Auditor"
    ):
        st.info(
            "Senior officer view: district-level monitoring "
            "and escalation visibility. Collector approval is "
            "not mandatory for every mutation. Configure statutory "
            "routing according to applicable rules."
        )
 
 
# ============================================================
# 9. LAND RECORDS
# ============================================================
 
with t_land:
    st.header("Land Records Management")
 
    if role in ("Admin", "Talathi"):
        with st.form("land_record_form"):
            village = st.text_input("Village Name")
            owner = st.text_input("Land Owner Name")
            survey_no = st.text_input("Survey / Gat Number")
 
            submit_record = st.form_submit_button(
                "Save Land Record"
            )
 
        if submit_record:
            if not village.strip() or not owner.strip() or not survey_no.strip():
                st.error("Please enter all required fields.")
            else:
                try:
                    result = add_land_record(
                        village.strip(),
                        owner.strip(),
                        survey_no.strip(),
                        role
                    )
 
                    st.success("Land record saved successfully.")
                    st.write(result)
 
                    audit(
                        role,
                        "LAND_RECORD_ADDED",
                        f"Village={village}, Survey={survey_no}"
                    )
 
                    st.rerun()
 
                except Exception as exc:
                    st.error(f"Unable to save record: {exc}")
    else:
        st.info("This role has read-only access to land records.")
 
    st.subheader("Available Land Records")
 
    try:
        land_records = get_land_records()
 
        if not land_records.empty:
            show_df(land_records)
        else:
            st.warning("No land records available.")
 
    except Exception as exc:
        st.error(f"Unable to load records: {exc}")
 
 
# ============================================================
# 10. DIGITAL EVIDENCE INTAKE - FIVE SUB TABS
# ============================================================
 
with t_intake:
    st.header("Digital Evidence Management")
 
    st.caption(
        "Evidence Registration | Search | SHA-256 Integrity "
        "| Forensic Examination | Evidence History"
    )
 
    tab_add, tab_search, tab_sha, tab_forensic, tab_history = st.tabs([
        "1. Add Evidence",
        "2. Search Evidence",
        "3. SHA-256 Verification",
        "4. Forensic Examination",
        "5. Evidence History"
    ])
 
    # --------------------------------------------------------
    # TAB 1 - ADD EVIDENCE
    # --------------------------------------------------------
 
    with tab_add:
        st.subheader("Register New Digital Evidence")
 
        if role in ("Admin", "Talathi"):
            with st.form(
                "evidence_intake_form",
                clear_on_submit=True
            ):
                uploaded_file = st.file_uploader(
                    "Upload Evidence File",
                    key="evidence_upload"
                )
 
                case_ref = st.text_input("Case Reference")
 
                evidence_description = st.text_area(
                    "Evidence Description / Notes"
                )
 
                submit_evidence = st.form_submit_button(
                    "Submit Evidence"
                )
 
            if submit_evidence:
                if uploaded_file is None:
                    st.error("Please select an evidence file.")
                elif not case_ref.strip():
                    st.error("Please enter Case Reference.")
                else:
                    try:
                        eid, filepath, digest = add_evidence(
                            uploaded_file.name,
                            uploaded_file.getvalue(),
                            case_ref.strip(),
                            role,
                            evidence_description.strip()
                        )
 
                        st.success("Evidence submitted successfully.")
 
                        st.json({
                            "evidence_id": eid,
                            "filename": uploaded_file.name,
                            "filepath": filepath,
                            "case_reference": case_ref,
                            "sha256": digest
                        })
 
                        audit(
                            role,
                            "EVIDENCE_UPLOADED",
                            f"Evidence ID={eid}; File={uploaded_file.name}"
                        )
 
                    except Exception as exc:
                        st.error(f"Evidence upload failed: {exc}")
        else:
            st.info("This role has read-only evidence access.")
 
    # --------------------------------------------------------
    # TAB 2 - SEARCH EVIDENCE
    # --------------------------------------------------------
 
    with tab_search:
        st.subheader("Search Registered Evidence")
 
        try:
            evidence_records = list_evidence()
 
            if evidence_records:
                evidence_df = pd.DataFrame(evidence_records)
 
                search_text = st.text_input(
                    "Search Evidence ID, Filename, Case Reference or Collector",
                    key="evidence_search_text"
                )
 
                filtered_df = evidence_df.copy()
 
                if search_text.strip():
                    search_value = search_text.strip().lower()
 
                    mask = filtered_df.astype(str).apply(
                        lambda col: col.str.lower().str.contains(
                            search_value,
                            regex=False,
                            na=False
                        )
                    ).any(axis=1)
 
                    filtered_df = filtered_df[mask]
 
                st.write(
                    f"Matching Evidence: {len(filtered_df)}"
                )
 
                show_df(filtered_df)
            else:
                st.info("No evidence records available.")
 
        except Exception as exc:
            st.error(f"Evidence search error: {exc}")
 
    # --------------------------------------------------------
    # TAB 3 - SHA-256 VERIFICATION
    # --------------------------------------------------------
 
    with tab_sha:
        st.subheader("SHA-256 Evidence Integrity Verification")
 
        try:
            evidence_records = list_evidence()
 
            if evidence_records:
                evidence_ids = [
                    item["evidence_id"]
                    for item in evidence_records
                ]
 
                selected_evidence_id = st.selectbox(
                    "Select Evidence ID",
                    evidence_ids,
                    key="intake_sha_id"
                )
 
                selected_evidence = get_evidence(
                    selected_evidence_id
                )
 
                if selected_evidence:
                    st.write("Evidence Details")
                    st.json(selected_evidence)
 
                if st.button(
                    "Verify SHA-256 Integrity",
                    key="intake_sha_button"
                ):
                    result = verify_evidence(
                        selected_evidence_id
                    )
 
                    st.subheader("Verification Result")
                    st.json(result)
 
                    status = result.get("status", "UNKNOWN")
 
                    if status == "INTEGRITY VERIFIED":
                        st.success("Evidence integrity verified.")
                    elif status == "INTEGRITY MISMATCH":
                        st.error("Integrity mismatch detected.")
                    else:
                        st.warning(status)
 
                    audit(
                        role,
                        "EVIDENCE_INTEGRITY_DETECTION",
                        f"Evidence ID={selected_evidence_id}; Status={status}"
                    )
            else:
                st.info("Upload evidence before verification.")
 
        except Exception as exc:
            st.error(f"SHA-256 verification error: {exc}")
 
        st.caption(
            "A matching SHA-256 hash indicates consistency with "
            "the stored reference hash. It does not independently "
            "prove authenticity or legal admissibility."
        )
 
    # --------------------------------------------------------
    # TAB 4 - FORENSIC EXAMINATION
    # --------------------------------------------------------
 
    with tab_forensic:
        st.subheader("Digital Forensic Examination")
 
        try:
            evidence_records = list_evidence()
 
            if evidence_records:
                forensic_ids = [
                    item["evidence_id"]
                    for item in evidence_records
                ]
 
                forensic_id = st.selectbox(
                    "Select Evidence for Examination",
                    forensic_ids,
                    key="intake_forensic_id"
                )
 
                if role in ("Admin", "Talathi"):
                    if st.button(
                        "Run Applicable Forensic Tools",
                        key="intake_forensic_button"
                    ):
                        try:
                            forensic_result = run_and_save_forensics(
                                forensic_id,
                                role
                            )
 
                            st.subheader(
                                "Forensic Examination Output"
                            )
 
                            st.json(forensic_result)
 
                            audit(
                                role,
                                "FORENSIC_EXAMINATION",
                                f"Evidence ID={forensic_id}"
                            )
 
                        except Exception as exc:
                            st.error(
                                f"Forensic examination failed: {exc}"
                            )
                else:
                    st.info("This role has read-only forensic access.")
            else:
                st.info("No evidence available for examination.")
 
            st.divider()
            st.subheader("Forensic Tool Availability")
 
            show_df(tool_availability())
 
        except Exception as exc:
            st.error(f"Forensic examination error: {exc}")
 
        st.info(
            "ExifTool must be installed and available on PATH. "
            "TShark requires PCAP or PCAPNG evidence files."
        )
 
    # --------------------------------------------------------
    # TAB 5 - EVIDENCE HISTORY
    # --------------------------------------------------------
 
    with tab_history:
        st.subheader("Evidence Registration History")
 
        try:
            history_records = list_evidence()
 
            if history_records:
                history_df = pd.DataFrame(history_records)
                show_df(history_df)
 
                st.download_button(
                    "Download Evidence History CSV",
                    data=history_df.to_csv(
                        index=False
                    ).encode("utf-8-sig"),
                    file_name="secureland_evidence_history.csv",
                    mime="text/csv"
                )
 
                st.divider()
                st.subheader("Chain of Custody History")
 
                history_ids = [
                    item["evidence_id"]
                    for item in history_records
                ]
 
                custody_id = st.selectbox(
                    "Select Evidence for Custody History",
                    history_ids,
                    key="intake_history_custody_id"
                )
 
                custody_history = get_custody(custody_id)
 
                if not custody_history.empty:
                    show_df(custody_history)
 
                    st.download_button(
                        "Download Custody History CSV",
                        data=custody_history.to_csv(
                            index=False
                        ).encode("utf-8-sig"),
                        file_name=f"custody_history_{custody_id}.csv",
                        mime="text/csv"
                    )
                else:
                    st.info("No custody events recorded.")
            else:
                st.info("Evidence history is empty.")
 
        except Exception as exc:
            st.error(f"Evidence history error: {exc}")
 
 
# ============================================================
# 11. EVIDENCE INTEGRITY
# ============================================================
 
with t_integrity:
    st.header("Evidence Integrity Verification")
 
    try:
        evidence_records = list_evidence()
 
        if evidence_records:
            evidence_ids = [
                r["evidence_id"]
                for r in evidence_records
            ]
 
            selected_id = st.selectbox(
                "Select Evidence ID",
                evidence_ids,
                key="integrity_evidence_id"
            )
 
            selected_details = get_evidence(selected_id)
 
            if selected_details:
                st.json(selected_details)
 
            if st.button(
                "Verify Evidence SHA-256",
                key="main_integrity_verify"
            ):
                verification = verify_evidence(selected_id)
 
                st.subheader("Verification Result")
                st.json(verification)
 
                audit(
                    role,
                    "EVIDENCE_INTEGRITY_CHECK",
                    f"Evidence ID={selected_id}"
                )
        else:
            st.warning("No evidence available.")
 
    except Exception as exc:
        st.error(f"Evidence integrity error: {exc}")
 
    st.caption(
        "A matching SHA-256 hash indicates consistency with "
        "the stored reference hash. It does not independently "
        "prove authenticity or legal admissibility."
    )
 
 
# ============================================================
# 12. CHAIN OF CUSTODY
# ============================================================
 
with t_custody:
    st.header("Digital Evidence - Chain of Custody")
 
    try:
        evidence_records = list_evidence()
 
        if evidence_records:
            evidence_ids = [
                r["evidence_id"]
                for r in evidence_records
            ]
 
            selected_id = st.selectbox(
                "Select Evidence",
                evidence_ids,
                key="custody_evidence_id"
            )
 
            if role in ("Admin", "Talathi"):
                with st.form("custody_form"):
                    action = st.selectbox(
                        "Action",
                        [
                            "Evidence Received",
                            "Evidence Examined",
                            "Evidence Transferred",
                            "Evidence Stored",
                            "Evidence Returned"
                        ]
                    )
 
                    remarks = st.text_area("Remarks")
 
                    submit_custody = st.form_submit_button(
                        "Save Custody Event"
                    )
 
                if submit_custody:
                    try:
                        add_custody_event(
                            selected_id,
                            action,
                            role,
                            remarks
                        )
 
                        st.success("Custody event saved.")
 
                        audit(
                            role,
                            "CUSTODY_EVENT_ADDED",
                            f"Evidence ID={selected_id}, Action={action}"
                        )
 
                        st.rerun()
 
                    except Exception as exc:
                        st.error(f"Custody error: {exc}")
 
            st.subheader("Custody History")
 
            custody_history = get_custody(selected_id)
 
            if not custody_history.empty:
                show_df(custody_history)
            else:
                st.info("No custody history found.")
 
        else:
            st.warning("Upload evidence before creating custody events.")
 
    except Exception as exc:
        st.error(f"Chain of custody error: {exc}")
 
 
# ============================================================
# 13. FORENSIC TOOLS
# ============================================================
 
with t_tools:
    st.header("Digital Forensics Tools")
 
    st.subheader("Tool Availability")
 
    try:
        show_df(pd.DataFrame(tool_availability()))
    except Exception as exc:
        st.error(f"Tool availability error: {exc}")
 
    st.divider()
    st.subheader("Run Forensic Examination")
 
    try:
        evidence_records = list_evidence()
 
        if evidence_records:
            evidence_ids = [
                r["evidence_id"]
                for r in evidence_records
            ]
 
            selected_id = st.selectbox(
                "Select Evidence for Examination",
                evidence_ids,
                key="forensic_evidence_id"
            )
 
            if role in ("Admin", "Talathi"):
                if st.button(
                    "Run Applicable Forensic Tools",
                    key="main_forensic_button"
                ):
                    try:
                        result = run_and_save_forensics(
                            selected_id,
                            role
                        )
 
                        st.subheader("Forensic Examination Output")
                        st.json(result)
 
                        audit(
                            role,
                            "FORENSIC_TOOLS_EXECUTED",
                            f"Evidence ID={selected_id}"
                        )
 
                    except Exception as exc:
                        st.error(
                            f"Forensic execution failed: {exc}"
                        )
            else:
                st.info("This role has read-only forensic access.")
        else:
            st.warning("No evidence files available.")
 
    except Exception as exc:
        st.error(f"Forensic tools error: {exc}")
 
    st.info(
        "TShark requires PCAP/PCAPNG files. "
        "ExifTool must be installed and available on PATH."
    )
 
 
# ============================================================
# 14. CENTRALIZED REPORTS & AUDIT
# ============================================================
 
with t_reports:
    st.header(
        "Centralized Report Management | "
        "एकत्रित अहवाल व्यवस्थापन"
    )
 
    st.caption(
        "58 Report Templates | Date Filters | PDF / Excel / CSV"
    )
 
    if role == "Citizen":
        st.warning(
            "Citizen report downloads are disabled until "
            "record-ownership filtering is implemented. "
            "This prevents exposure of other applicants' information."
        )
    else:
        try:
            catalog = get_report_catalog()
 
            report_groups = sorted(
                set(x["group"] for x in catalog)
            )
 
            rg1, rg2 = st.columns([1, 2])
 
            with rg1:
                selected_group = st.selectbox(
                    "Report Category / अहवाल प्रकार",
                    report_groups,
                    key="central_report_group"
                )
 
            available = [
                x for x in catalog
                if x["group"] == selected_group
            ]
 
            with rg2:
                selected_label = st.selectbox(
                    "Select Report / अहवाल निवडा",
                    available,
                    format_func=lambda x: (
                        f"{x['id']} — {x['title_en']} / {x['title_mr']}"
                    ),
                    key="central_report_choice"
                )
 
            fc1, fc2, fc3 = st.columns(3)
 
            with fc1:
                report_start = st.date_input(
                    "From Date",
                    value=None,
                    key="central_report_start"
                )
 
            with fc2:
                report_end = st.date_input(
                    "To Date",
                    value=None,
                    key="central_report_end"
                )
 
            with fc3:
                report_keyword = st.text_input(
                    "Search keyword",
                    key="central_report_keyword"
                )
 
            if (
                report_start
                and report_end
                and report_start > report_end
            ):
                st.error("From Date cannot be after To Date.")
            elif st.button(
                "Generate Report / अहवाल तयार करा",
                type="primary",
                key="central_generate_report"
            ):
                db_path = get_db_path()
 
                meta, report_df = generate_report(
                    selected_label["id"],
                    db_path,
                    report_start.isoformat() if report_start else None,
                    report_end.isoformat() if report_end else None,
                    report_keyword.strip() or None,
                    generated_by=role
                )
 
                st.session_state["central_report_meta"] = meta
                st.session_state["central_report_df"] = report_df
 
                audit(
                    role,
                    "CENTRAL_REPORT_GENERATED",
                    selected_label["id"] + " / " + selected_label["title_en"]
                )
 
            if "central_report_meta" in st.session_state:
                meta = st.session_state["central_report_meta"]
                report_df = st.session_state["central_report_df"]
 
                m1, m2, m3 = st.columns(3)
 
                m1.metric("Report ID", meta["report_id"])
                m2.metric("Records", meta["row_count"])
                m3.metric("Generated By", meta["generated_by"])
 
                st.caption(
                    "Generated at: "
                    + meta["generated_at"]
                    + " | Source: "
                    + meta["source_table"]
                )
 
                if report_df.empty:
                    st.info(
                        "या report साठी सध्या उपलब्ध local database मध्ये "
                        "records नाहीत. संबंधित data integration आवश्यक असू शकते."
                    )
                else:
                    show_df(report_df)
 
                ex1, ex2, ex3 = st.columns(3)
 
                with ex1:
                    st.download_button(
                        "Download CSV",
                        export_csv(report_df),
                        file_name=meta["report_id"] + ".csv",
                        mime="text/csv",
                        key="central_csv"
                    )
 
                with ex2:
                    st.download_button(
                        "Download Excel",
                        export_excel(meta, report_df),
                        file_name=meta["report_id"] + ".xlsx",
                        mime=(
                            "application/vnd.openxmlformats-officedocument."
                            "spreadsheetml.sheet"
                        ),
                        key="central_xlsx"
                    )
 
                with ex3:
                    st.download_button(
                        "Download PDF",
                        export_pdf(meta, report_df),
                        file_name=meta["report_id"] + ".pdf",
                        mime="application/pdf",
                        key="central_pdf"
                    )
 
            st.divider()
 
            st.caption(
                "58 templates. Reports read from available local "
                "prototype tables. Missing source datasets remain empty "
                "until their modules/data are integrated."
            )
 
        except Exception as report_exc:
            st.error(
                f"Centralized Reports module error: {report_exc}"
            )
 
    st.divider()
    st.header("Legacy Reports & Audit Management")
 
    try:
        land_records = get_land_records()
        evidence_records = list_evidence()
        audit_records = get_audit_log()
 
        st.subheader("Land Records Report")
        show_df(land_records)
 
        st.download_button(
            "Download Land Records CSV",
            data=land_records.to_csv(
                index=False
            ).encode("utf-8-sig"),
            file_name="secureland_land_records.csv",
            mime="text/csv"
        )
 
        st.divider()
        st.subheader("Evidence Report")
 
        evidence_df = pd.DataFrame(evidence_records)
        show_df(evidence_df)
 
        st.download_button(
            "Download Evidence CSV",
            data=evidence_df.to_csv(
                index=False
            ).encode("utf-8-sig"),
            file_name="secureland_evidence_report.csv",
            mime="text/csv"
        )
 
        st.divider()
        st.subheader("Audit Log")
        show_df(audit_records)
 
        st.download_button(
            "Download Audit CSV",
            data=audit_records.to_csv(
                index=False
            ).encode("utf-8-sig"),
            file_name="secureland_audit_log.csv",
            mime="text/csv"
        )
 
        st.divider()
        st.subheader("Generate PDF Summary")
 
        if st.button("Generate SecureLand PDF Report"):
            report_content = [
                f"Generated On: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                f"Generated By: {role}",
                f"Total Land Records: {len(land_records)}",
                f"Total Evidence Files: {len(evidence_records)}",
                "",
                "LAND RECORDS",
                land_records.to_string(index=False),
                "",
                "EVIDENCE REGISTER",
                str(evidence_records)
            ]
 
            pdf_bytes = create_secureland_pdf(
                "SecureLand System Summary Report",
                "\n".join(report_content)
            )
 
            st.download_button(
                "Download PDF Report",
                data=pdf_bytes,
                file_name="SecureLand_Report.pdf",
                mime="application/pdf"
            )
 
            audit(
                role,
                "PDF_REPORT_GENERATED",
                "SecureLand System Summary Report"
            )
 
    except Exception as exc:
        st.error(f"Reports module error: {exc}")
 
 
# ============================================================
# 15. LAND RECORD INTEGRITY
# ============================================================
 
with t_land_integrity:
    st.header("Land Record Integrity Verification")
 
    try:
        land_records = get_land_records()
 
        if not land_records.empty:
            record_ids = land_records["id"].tolist()
 
            selected_record_id = st.selectbox(
                "Select Land Record",
                record_ids,
                key="land_integrity_record_id"
            )
 
            selected_record = get_land_record(
                selected_record_id
            )
 
            if selected_record:
                st.json(selected_record)
 
            if st.button(
                "Verify Land Record Integrity",
                key="land_integrity_verify_button"
            ):
                result = verify_land_record_integrity(
                    selected_record_id
                )
 
                st.json(result)
 
                if result.get("status") == "INTEGRITY VERIFIED":
                    st.success("Integrity verification successful.")
                else:
                    st.warning(
                        "Integrity verification requires investigation."
                    )
 
                audit(
                    role,
                    "LAND_RECORD_INTEGRITY_CHECK",
                    f"Land Record ID={selected_record_id}"
                )
 
            st.subheader("Integrity Verification History")
 
            integrity_history = get_integrity_history(
                selected_record_id
            )
 
            if not integrity_history.empty:
                show_df(integrity_history)
            else:
                st.info("No integrity history available.")
 
        else:
            st.warning("No land records available.")
 
    except Exception as exc:
        st.error(f"Land integrity error: {exc}")
 
 
# ============================================================
# 16. FRAUD RISK ANALYSIS
# ============================================================
 
with t_fraud:
    st.header("Land Record Fraud Risk Analysis")
 
    st.info(
        "This prototype uses rule-based checks. "
        "It is not a trained AI fraud detection model."
    )
 
    try:
        land_records = get_land_records()
 
        if not land_records.empty:
            record_ids = land_records["id"].tolist()
 
            selected_risk_id = st.selectbox(
                "Select Land Record",
                record_ids,
                key="fraud_risk_record_id"
            )
 
            if st.button(
                "Analyze Fraud Risk",
                key="fraud_risk_analyze_button"
            ):
                risk_result = analyze_land_record(
                    selected_risk_id
                )
 
                st.json(risk_result)
 
                risk_level = risk_result.get(
                    "risk_level",
                    "UNKNOWN"
                )
 
                risk_score = risk_result.get(
                    "risk_score",
                    0
                )
 
                st.metric("Risk Score", risk_score)
                st.metric("Risk Level", risk_level)
 
                if risk_level == "HIGH":
                    st.error(
                        "High-risk indicators detected. Manual review required."
                    )
                elif risk_level == "MEDIUM":
                    st.warning(
                        "Potential risk indicators detected."
                    )
                elif risk_level == "LOW":
                    st.success(
                        "No configured risk rules were triggered."
                    )
 
                audit(
                    role,
                    "LAND_RECORD_RISK_ANALYSIS",
                    f"Record={selected_risk_id}; Risk={risk_level}"
                )
 
            st.subheader("Risk Analysis History")
 
            risk_history = get_risk_history(
                selected_risk_id
            )
 
            if not risk_history.empty:
                show_df(risk_history)
            else:
                st.info("No risk history available.")
 
        else:
            st.warning("No land records available.")
 
        st.divider()
        st.subheader("Overall Risk Summary")
 
        risk_summary = get_risk_summary()
 
        if not risk_summary.empty:
            show_df(risk_summary)
        else:
            st.info("No risk analysis data available.")
 
    except Exception as exc:
        st.error(f"Fraud risk module error: {exc}")
 
 
# ============================================================
# 17. HASH-LINKED BLOCKCHAIN LEDGER
# ============================================================
 
with t_ledger:
    st.header("Blockchain / Hash-Linked Ledger")
 
    st.info(
        "This prototype implements a hash-linked ledger in SQLite. "
        "It is not a distributed blockchain network."
    )
 
    try:
        land_records = get_land_records()
 
        if not land_records.empty:
            record_ids = land_records["id"].tolist()
 
            selected_ledger_id = st.selectbox(
                "Select Land Record",
                record_ids,
                key="ledger_record_id"
            )
 
            if role in ("Admin", "Talathi"):
                if st.button(
                    "Create Ledger Snapshot",
                    key="ledger_snapshot_button"
                ):
                    try:
                        ledger_result = add_ledger_entry(
                            selected_ledger_id,
                            action="LAND_RECORD_SNAPSHOT",
                            created_by=role
                        )
 
                        st.json(ledger_result)
 
                        if ledger_result.get("status") == "LEDGER ENTRY CREATED":
                            st.success("Ledger snapshot created.")
                        else:
                            st.warning(
                                "Ledger entry could not be created."
                            )
 
                        audit(
                            role,
                            "LEDGER_SNAPSHOT_CREATED",
                            f"Land Record ID={selected_ledger_id}"
                        )
 
                    except Exception as exc:
                        st.error(f"Ledger creation failed: {exc}")
 
            else:
                st.info("This role has read-only ledger access.")
 
        else:
            st.warning("No land records available.")
 
        st.divider()
        st.subheader("Ledger Chain Verification")
 
        if st.button(
            "Verify Complete Ledger Chain",
            key="ledger_verify_button"
        ):
            try:
                chain_result = verify_ledger_chain()
                st.json(chain_result)
 
                if (
                    isinstance(chain_result, dict)
                    and chain_result.get("status") == "CHAIN VERIFIED"
                ):
                    st.success(
                        "Ledger hash chain verification successful."
                    )
                else:
                    st.warning(
                        "Check the ledger verification result."
                    )
 
                audit(
                    role,
                    "LEDGER_CHAIN_VERIFICATION",
                    str(chain_result)
                )
 
            except Exception as exc:
                st.error(f"Ledger verification error: {exc}")
 
        st.divider()
        st.subheader("Ledger History")
 
        ledger_history = get_ledger_history()
 
        if not ledger_history.empty:
            show_df(ledger_history)
        else:
            st.info("No ledger entries available.")
 
    except Exception as exc:
        st.error(f"Blockchain ledger module error: {exc}")
 
 
# ============================================================
# 18. CENTRALIZED DETECTION CENTER
# ============================================================
 
with t_detection:
    st.header("🧠 Centralized Detection Center")
    st.caption(
        "Rule-based detection across land records, documents, "
        "evidence integrity, fraud indicators and ledger checks."
    )
 
    st.warning(
        "Educational prototype only. Detection findings are indicators, "
        "not proof of fraud, forgery or legal wrongdoing."
    )
 
    detection_roles = (
        "Admin", "Talathi", "Circle Officer", "Naib Tahsildar",
        "Tahsildar", "SDO", "Deputy Collector",
        "Additional Collector", "Collector"
    )
    can_run_detection = role in detection_roles
 
    ml_status = ml_model_status()
    st.info(
        "Detection mode: Rule-Based | ML Model: "
        + str(ml_status.get("status", "UNKNOWN"))
    )
    st.caption(ml_status.get("message", ""))
 
    if not can_run_detection:
        st.info(
            "This role has read-only access to Detection Center. "
            "An authorized officer can run checks."
        )
 
    detection_file_tab, detection_land_tab, detection_risk_tab, detection_ledger_tab, detection_workflow_tab, detection_history_tab = st.tabs([
        "Document & Evidence",
        "Land Record Checks",
        "Fraud Risk Rules",
        "Ledger Verification",
        "File Compare & Workflow",
        "Detection History"
    ])
 
    # --------------------------------------------------------
    # DOCUMENT / EVIDENCE FILE DETECTION
    # --------------------------------------------------------
    with detection_file_tab:
        st.subheader("Document Tampering Indicators & Evidence Hash Check")
        uploaded_detection_file = st.file_uploader(
            "Upload PDF / Image / CSV / JSON / Other Document",
            key="central_detection_file"
        )
        expected_reference_hash = st.text_input(
            "Optional reference SHA-256 hash",
            key="central_detection_expected_hash"
        )
 
        if st.button(
            "Run Document Detection",
            key="central_detection_run_document",
            disabled=(not can_run_detection or uploaded_detection_file is None)
        ):
            temp_path = None
            try:
                import tempfile
                suffix = os.path.splitext(uploaded_detection_file.name)[1]
                with tempfile.NamedTemporaryFile(
                    prefix="secureland_detection_",
                    suffix=suffix,
                    delete=False
                ) as temp_file:
                    temp_file.write(uploaded_detection_file.getvalue())
                    temp_path = temp_file.name
 
                if expected_reference_hash.strip():
                    result = detect_evidence(
                        temp_path,
                        expected_reference_hash.strip()
                    )
                else:
                    result = detect_document(temp_path)
 
                result["filename"] = uploaded_detection_file.name
                saved_status = save_detection_result(
                    result,
                    generated_by=role
                )
                st.success("Detection completed and saved: " + saved_status)
                st.json(result)
                audit(
                    role,
                    "CENTRAL_DOCUMENT_DETECTION",
                    "File=" + uploaded_detection_file.name
                )
            except Exception as exc:
                st.error("Document detection failed: " + str(exc))
            finally:
                if temp_path and os.path.exists(temp_path):
                    try:
                        os.remove(temp_path)
                    except OSError:
                        pass
 
        st.caption(
            "File signature and metadata checks are limited indicators. "
            "A hash mismatch means the bytes differ from the supplied "
            "reference; it does not by itself prove tampering."
        )
 
    # --------------------------------------------------------
    # LAND RECORD FIELD CHECKS
    # --------------------------------------------------------
    with detection_land_tab:
        st.subheader("7/12, 8A, Mutation & Property Record Basic Checks")
        st.caption(
            "Current engine checks required fields (village, owner, "
            "survey number) and duplicate survey numbers in supplied records."
        )
 
        with st.form("central_land_detection_form"):
            record_type = st.selectbox(
                "Record Type",
                ["7/12 Record", "8A Record", "Mutation Record",
                 "Property Card", "Land Map", "General Land Record"]
            )
            detection_village = st.text_input("Village / गाव")
            detection_owner = st.text_input("Owner / खातेदार")
            detection_survey = st.text_input("Survey / Gat Number")
            run_land_check = st.form_submit_button(
                "Run Land Record Detection",
                disabled=not can_run_detection
            )
 
        if run_land_check:
            try:
                current_record = {
                    "village": detection_village,
                    "owner": detection_owner,
                    "survey_no": detection_survey
                }
                existing_records = []
                try:
                    existing_df = get_land_records()
                    if isinstance(existing_df, pd.DataFrame) and not existing_df.empty:
                        existing_records = existing_df.to_dict("records")
                except Exception:
                    existing_records = []
 
                result = detect_land_record(
                    current_record,
                    existing_records=existing_records
                )
                result["service"] = record_type + " Detection"
                saved_status = save_detection_result(
                    result,
                    generated_by=role
                )
                st.success("Land record check saved: " + saved_status)
                st.json(result)
                audit(
                    role,
                    "CENTRAL_LAND_RECORD_DETECTION",
                    "Type=" + record_type + "; Survey=" + detection_survey
                )
            except Exception as exc:
                st.error("Land record detection failed: " + str(exc))
 
    # --------------------------------------------------------
    # RULE-BASED FRAUD RISK CHECKS
    # --------------------------------------------------------
    with detection_risk_tab:
        st.subheader("Rule-Based Fraud Risk Indicators")
        with st.form("central_fraud_detection_form"):
            flag_duplicate = st.checkbox("Duplicate document indicator")
            flag_hash_mismatch = st.checkbox("Reference hash mismatch")
            flag_missing_fields = st.checkbox("Missing required fields")
            flag_unusual_activity = st.checkbox("Unusual activity indicator")
            run_risk_check = st.form_submit_button(
                "Calculate Risk Indicator",
                disabled=not can_run_detection
            )
 
        if run_risk_check:
            try:
                result = detect_fraud_risk({
                    "duplicate_document": flag_duplicate,
                    "hash_mismatch": flag_hash_mismatch,
                    "missing_required_fields": flag_missing_fields,
                    "unusual_activity": flag_unusual_activity
                })
                saved_status = save_detection_result(
                    result,
                    generated_by=role
                )
                st.metric("Risk Indicator Score", result.get("risk_score", 0))
                st.write("Status:", result.get("status", saved_status))
                st.json(result)
                st.caption(
                    "This is a rule-based indicator score, not a probability "
                    "that fraud occurred."
                )
                audit(
                    role,
                    "CENTRAL_FRAUD_RULE_CHECK",
                    "Score=" + str(result.get("risk_score", 0))
                )
            except Exception as exc:
                st.error("Risk analysis failed: " + str(exc))
 
    # --------------------------------------------------------
    # HASH-LINKED LEDGER CHECK
    # --------------------------------------------------------
    with detection_ledger_tab:
        st.subheader("Blockchain / Hash-Linked Ledger Check")
        st.caption(
            "The current project uses a local SQLite hash-linked ledger; "
            "it is not a distributed blockchain network."
        )
        if st.button(
            "Verify Ledger Chain",
            key="central_detection_ledger_button",
            disabled=not can_run_detection
        ):
            try:
                result = detect_ledger()
                saved_status = save_detection_result(
                    result,
                    generated_by=role
                )
                st.write("Detection save status:", saved_status)
                st.json(result)
                audit(role, "CENTRAL_LEDGER_DETECTION", str(result))
            except Exception as exc:
                st.error("Ledger verification failed: " + str(exc))
 
 
    # --------------------------------------------------------
    # FILE COMPARISON / WORKFLOW CHECKS
    # --------------------------------------------------------
    with detection_workflow_tab:
        st.subheader("Original vs Uploaded File Comparison")
        st.caption(
            "SHA-256 comparison detects whether two files are byte-identical. "
            "A difference is not proof of tampering."
        )
        original_upload = st.file_uploader(
            "Upload Original / Reference File",
            key="central_detection_original"
        )
        changed_upload = st.file_uploader(
            "Upload Current / Submitted File",
            key="central_detection_changed"
        )
 
        if st.button(
            "Compare Files",
            key="central_detection_compare_button",
            disabled=(not can_run_detection or original_upload is None or changed_upload is None)
        ):
            original_path = None
            changed_path = None
            try:
                import tempfile
                with tempfile.NamedTemporaryFile(
                    prefix="secureland_original_",
                    suffix=os.path.splitext(original_upload.name)[1],
                    delete=False
                ) as f1:
                    f1.write(original_upload.getvalue())
                    original_path = f1.name
                with tempfile.NamedTemporaryFile(
                    prefix="secureland_current_",
                    suffix=os.path.splitext(changed_upload.name)[1],
                    delete=False
                ) as f2:
                    f2.write(changed_upload.getvalue())
                    changed_path = f2.name
 
                result = compare_files(original_path, changed_path)
                result["service"] = "Original vs Uploaded File Comparison"
                result["filename"] = changed_upload.name
                saved_status = save_detection_result(result, generated_by=role)
                st.success("Comparison saved: " + saved_status)
                st.json(result)
                audit(
                    role,
                    "CENTRAL_FILE_COMPARISON",
                    "Original=" + original_upload.name + "; Current=" + changed_upload.name
                )
            except Exception as exc:
                st.error("File comparison failed: " + str(exc))
            finally:
                for temp_path in (original_path, changed_path):
                    if temp_path and os.path.exists(temp_path):
                        try:
                            os.remove(temp_path)
                        except OSError:
                            pass
 
        st.divider()
        st.subheader("Government Workflow Anomaly Indicators")
        st.caption(
            "Checks available workflow rows for missing current role or "
            "a case status marked OVERDUE."
        )
        if st.button(
            "Analyze Visible Workflow Cases",
            key="central_detection_workflow_button",
            disabled=not can_run_detection
        ):
            try:
                cases = list_cases(role, include_all=True)
                if not cases:
                    st.info("No workflow cases are available.")
                else:
                    combined_findings = []
                    analyzed = 0
                    for case_item in cases:
                        workflow_result = detect_workflow({
                            "current_role": case_item.get("current_role"),
                            "status": case_item.get("status")
                        })
                        analyzed += 1
                        for finding in workflow_result.get("findings", []):
                            if finding.get("level") != "INFO":
                                combined_findings.append({
                                    "level": finding.get("level"),
                                    "title": finding.get("title"),
                                    "detail": (
                                        "Application "
                                        + str(case_item.get("application_no", case_item.get("id", "N/A")))
                                        + ": "
                                        + str(finding.get("detail", ""))
                                    ),
                                    "points": finding.get("points", 0)
                                })
                    if not combined_findings:
                        combined_findings = [{
                            "level": "INFO",
                            "title": "No Configured Workflow Rule Triggered",
                            "detail": "No missing-role or OVERDUE status indicator was found in supplied cases.",
                            "points": 0
                        }]
                    result = {
                        "service": "Government Workflow Detection",
                        "findings": combined_findings,
                        "cases_analyzed": analyzed
                    }
                    saved_status = save_detection_result(result, generated_by=role)
                    st.success(
                        str(analyzed) + " workflow cases checked. " + saved_status
                    )
                    st.json(result)
                    audit(
                        role,
                        "CENTRAL_WORKFLOW_DETECTION",
                        "Cases analyzed=" + str(analyzed)
                    )
            except Exception as exc:
                st.error("Workflow detection failed: " + str(exc))
 
    # --------------------------------------------------------
    # DETECTION HISTORY
    # --------------------------------------------------------
    with detection_history_tab:
        st.subheader("Central Detection History")
        try:
            history = get_detection_history()
            if history:
                history_df = pd.DataFrame(history)
                show_df(history_df)
                st.download_button(
                    "Download Detection History CSV",
                    data=history_df.to_csv(index=False).encode("utf-8-sig"),
                    file_name="secureland_detection_history.csv",
                    mime="text/csv",
                    key="central_detection_history_csv"
                )
            else:
                st.info("No detection history available yet.")
        except Exception as exc:
            st.error("Unable to load detection history: " + str(exc))
 
 
# ============================================================
# 19. APPLICATION FOOTER
# ============================================================
 
st.divider()
 
st.caption(
    "SecureLand State Innovation Edition | "
    "CyberBridge Digital Solutions Pune"
)
 
st.caption(
    "Bridging Technology, Security & Digital Trust"
)
 
st.caption(
    "For demonstration and research purposes. "
    "Not an official government land-record platform."
)
