"""SecureLand Government Workflow Upgrade - Streamlit entry point.
Run: streamlit run secureland_v2.py
Prototype only: no statutory approval, government integration or real e-signature.
"""
import os, hmac, hashlib
import pandas as pd
import streamlit as st
from database import init_db, get_land_records, add_land_record, add_audit, get_audit_log
from governance import (db as governance_db, init_governance, dashboard_counts, create_mutation, list_mutations,
    update_mutation, create_grievance, list_grievances, update_grievance,
    workflow_history, add_document)
from forensics import sha256_file

st.set_page_config(page_title="SecureLand Maharashtra | Governance",page_icon="🏛️",layout="wide")
init_db(); init_governance()
st.title("🏛️ SecureLand Maharashtra")
st.caption("Integrated Land Records • Mutation Workflow • Citizen Services • Digital Evidence")
st.warning("Research / demonstration prototype. Not an official Maharashtra Government portal. Do not enter real Aadhaar, bank, or confidential citizen data.")

def get_secret(key):
    try:
        value=st.secrets.get(key,"")
    except Exception:
        value=""
    return str(value or os.getenv(key,"")).strip()

ROLES=["Citizen","Talathi","Tahsildar","Admin"]
passwords={r:get_secret("SECURELAND_"+r.upper()+"_PASSWORD") for r in ROLES}
if not st.session_state.get("authenticated"):
    st.sidebar.subheader("Secure Login")
    role=st.sidebar.selectbox("Role",ROLES)
    pwd=st.sidebar.text_input("Password",type="password")
    st.sidebar.caption("Configure SECURELAND_CITIZEN_PASSWORD, SECURELAND_TALATHI_PASSWORD, SECURELAND_TAHSILDAR_PASSWORD and SECURELAND_ADMIN_PASSWORD as deployment secrets.")
    if st.sidebar.button("Login"):
        expected=passwords[role]
        if expected and hmac.compare_digest(pwd,expected):
            st.session_state.authenticated=True; st.session_state.role=role
            st.session_state.actor=role; add_audit(role,"LOGIN","SecureLand V2 login"); st.rerun()
        st.sidebar.error("Invalid credentials or password not configured.")
    st.info("Please log in. No default passwords are provided.")
    st.stop()

role=st.session_state.role
actor=st.session_state.actor
st.sidebar.success(f"Signed in: {role}")
if st.sidebar.button("Logout"):
    add_audit(actor,"LOGOUT","SecureLand V2 logout")
    for k in ["authenticated","role","actor"]: st.session_state.pop(k,None)
    st.rerun()

tabs=st.tabs(["Overview","Land Register","Mutation Applications","Citizen Grievances","Document Register","Audit & Workflow","System Guide"])
t_over,t_land,t_mut,t_grv,t_docs,t_audit,t_guide=tabs

with t_over:
    st.subheader("Administrative Overview")
    counts=dashboard_counts()
    cols=st.columns(3)
    labels=[("land_records","Land records"),("mutation_applications","Mutation applications"),("grievances","Grievances"),("evidence","Evidence files"),("document_register","Documents"),("audit_log","Audit events")]
    for i,(key,label) in enumerate(labels): cols[i%3].metric(label,counts.get(key,0))
    st.info("Counts reflect this local prototype database. They are not official departmental statistics.")

with t_land:
    st.subheader("Land Record Register")
    if role in ["Admin","Talathi","Tahsildar"]:
        with st.form("land_add"):
            a,b,c=st.columns(3)
            village=a.text_input("Village")
            owner=b.text_input("Recorded owner name")
            survey=c.text_input("Survey / Gat number")
            submitted=st.form_submit_button("Add prototype record")
        if submitted:
            if village.strip() and owner.strip() and survey.strip():
                rid,digest=add_land_record(village.strip(),owner.strip(),survey.strip(),actor)
                st.success(f"Prototype record #{rid} created. SHA-256: {digest}")
            else: st.error("All fields are required.")
    df=get_land_records()
    if not df.empty: st.dataframe(df,hide_index=True,use_container_width=True)
    else: st.info("No land records available.")
    st.caption("This register does not fetch or certify 7/12, 8A, property card or ownership from government sources.")

with t_mut:
    st.subheader("Mutation / फेरफार Workflow")
    if role=="Citizen":
        with st.form("mutation_form"):
            a,b,c=st.columns(3)
            applicant=a.text_input("Applicant full name")
            contact=b.text_input("Contact (optional)")
            district=c.text_input("District")
            d,e,f=st.columns(3)
            taluka=d.text_input("Taluka"); village=e.text_input("Village"); survey=f.text_input("Survey / Gat No.")
            mtype=st.selectbox("Mutation type",["Inheritance / वारस नोंद","Sale / खरेदी-विक्री","Partition / वाटणी","Mortgage / बोजा","Correction / दुरुस्ती","Other"])
            details=st.text_area("Application details (do not include sensitive ID numbers)")
            ok=st.form_submit_button("Submit prototype application")
        if ok:
            if all(x.strip() for x in [applicant,district,taluka,village,survey,details]):
                number=create_mutation(applicant,contact,district,taluka,village,survey,mtype,details)
                st.success(f"Application submitted: {number}")
            else: st.error("Please complete all required fields.")
    else:
        status_filter=st.selectbox("Filter status",["ALL","SUBMITTED","UNDER_REVIEW","CLARIFICATION_REQUIRED","RECOMMENDED","APPROVED","REJECTED"])
        items=list_mutations(status_filter)
        if items: st.dataframe(pd.DataFrame(items),use_container_width=True,hide_index=True)
        else: st.info("No applications in this filter.")
        if role in ["Admin","Talathi","Tahsildar"] and items:
            chosen=st.selectbox("Application ID",[x["id"] for x in items])
            new_status=st.selectbox("New status",["UNDER_REVIEW","CLARIFICATION_REQUIRED","RECOMMENDED","APPROVED","REJECTED"])
            remarks=st.text_area("Officer remarks")
            if st.button("Update application workflow"):
                if new_status in ["APPROVED","REJECTED"] and role!="Tahsildar" and role!="Admin":
                    st.error("Only Tahsildar/Admin role may perform final decision in this prototype.")
                else:
                    update_mutation(chosen,new_status,actor,remarks)
                    st.success("Workflow updated."); st.rerun()
    if role=="Citizen":
        mine=st.text_input("To track, enter exact applicant name")
        if mine:
            rows=[x for x in list_mutations() if x["applicant"].casefold()==mine.casefold()]
            st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True) if rows else st.info("No matching applications.")

with t_grv:
    st.subheader("Citizen Grievance / तक्रार निवारण")
    if role=="Citizen":
        with st.form("grievance_form"):
            name=st.text_input("Name"); contact=st.text_input("Contact (optional)")
            category=st.selectbox("Category",["Land record correction","Mutation delay","Document access","Fraud suspicion","Portal issue","Other"])
            subject=st.text_input("Subject"); desc=st.text_area("Description")
            ok=st.form_submit_button("Register grievance")
        if ok:
            if name.strip() and subject.strip() and desc.strip():
                ticket=create_grievance(name,contact,category,subject,desc)
                st.success(f"Grievance registered: {ticket}")
            else: st.error("Name, subject and description are required.")
    else:
        rows=list_grievances()
        if rows: st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)
        else: st.info("No grievances.")
        if rows and role in ["Admin","Talathi","Tahsildar"]:
            gid=st.selectbox("Grievance ID",[r["id"] for r in rows])
            status=st.selectbox("Update status",["IN_PROGRESS","AWAITING_CITIZEN","RESOLVED","CLOSED"])
            resolution=st.text_area("Action / resolution note")
            if st.button("Update grievance"):
                update_grievance(gid,status,actor,resolution); st.success("Grievance updated."); st.rerun()

with t_docs:
    st.subheader("Document Register & Integrity")
    if role in ["Admin","Talathi","Tahsildar"]:
        with st.form("doc_form"):
            ref=st.text_input("Reference / application number")
            dtype=st.selectbox("Document type",["Supporting document","Order","Notice","Inspection report","Other"])
            title=st.text_input("Document title")
            upload=st.file_uploader("Upload non-sensitive test document")
            ok=st.form_submit_button("Register document")
        if ok:
            if ref.strip() and title.strip() and upload:
                data=upload.getvalue()
                did,digest=add_document(ref,dtype,title,upload.name,data,actor)
                st.success(f"Document #{did} registered. SHA-256: {digest}")
            else: st.error("Reference, title and file are required.")
    with governance_db() as c:
        docs=pd.read_sql_query("SELECT id,reference_no,document_type,title,file_name,sha256,uploaded_by,created_at FROM document_register ORDER BY id DESC",c)
    if not docs.empty: st.dataframe(docs,use_container_width=True,hide_index=True)
    else: st.info("No registered documents.")

with t_audit:
    st.subheader("Audit Trail & Workflow History")
    if role=="Admin":
        logs=get_audit_log()
        st.dataframe(logs,use_container_width=True,hide_index=True) if not logs.empty else st.info("No audit events.")
    else:
        st.info("Full audit log is restricted to Admin.")
    kind=st.selectbox("Workflow entity",["MUTATION","GRIEVANCE"])
    entity_id=st.number_input("Application / grievance database ID",min_value=1,step=1)
    if st.button("View workflow history"):
        history=workflow_history(kind,int(entity_id))
        st.dataframe(pd.DataFrame(history),use_container_width=True,hide_index=True) if history else st.info("No workflow events found.")

with t_guide:
    st.subheader("Deployment & Governance Notes")
    st.markdown("""
- Preserve the original `app.py`; launch this expanded workflow portal using `streamlit run secureland_v2.py`.
- Configure unique, strong passwords using deployment secrets; never commit secrets.toml or credentials to GitHub.
- Back up the SQLite database and evidence directory before every migration or deployment.
- Before real use, replace SQLite with managed PostgreSQL, implement MFA, individual named accounts, session expiry, encryption/key management, rate limiting, malware scanning and independent security testing.
- Integrate only authorized government APIs after written access approval. Do not scrape or imitate official portals.
- Add legally approved digital-signature/eSign, retention schedules, accessibility, Marathi localization and departmental SOPs before production.
- AI risk scores are decision-support flags only; they must never automatically alter ownership or approve/reject a mutation.
- The hash-linked ledger is tamper-evident within this application, not a decentralized blockchain.
""")
    st.code("streamlit run secureland_v2.py",language="bash")

st.divider()
st.caption("SecureLand prototype • CyberBridge Digital Solutions Pune • Not an official government service")
