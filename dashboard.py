"""Optional Streamlit dashboard for SecureLand State Innovation Edition."""
import streamlit as st
from .db import init_db, rows
from .security import verify_ledger

st.set_page_config(page_title='SecureLand State Innovation',layout='wide')
init_db()
st.title('SecureLand State Innovation Edition')
st.caption('Maharashtra State – Development Prototype | Synthetic/demo data only')
role=st.sidebar.selectbox('Demo role',['StateAdmin','DistrictAdmin','Tahsildar','Talathi','Citizen','ForensicOfficer','Auditor'])
st.sidebar.info(f'Current demo role: {role}. Production identity integration is not enabled.')
modules=['Maharashtra Land Intelligence Grid','SecureLand Forensic Trust Engine','GeoSecure Maharashtra','MahaLand Citizen Connect','State Land Governance Command Centre','Digital Mutation Notice System','Land Dispute Intelligence','Talathi Mobile Offline Sync','Government Integration Gateway','Disaster & Encroachment Monitoring','Fraud Prevention & Detection Engine']
with st.expander('Five Innovation Pillars',expanded=True):
    cols=st.columns(5)
    for col,name in zip(cols,modules): col.metric(name.split()[0], 'Ready for build')
summary={
 'Land Records':rows('SELECT COUNT(*) AS n FROM land_records')[0]['n'],
 'Pending Mutations':rows("SELECT COUNT(*) AS n FROM mutation_applications WHERE status NOT IN ('approved','rejected')")[0]['n'],
 'Open Grievances':rows("SELECT COUNT(*) AS n FROM grievances WHERE status='open'")[0]['n'],
 'Evidence Items':rows('SELECT COUNT(*) AS n FROM evidence_items')[0]['n'],
}
cols=st.columns(4)
for col,(label,value) in zip(cols,summary.items()): col.metric(label,value)
tabs=st.tabs(['Land Intelligence','Forensic Trust','GeoSecure','Citizen Connect','Command Centre','Fraud Prevention & Detection'])
with tabs[0]:
    st.subheader('Land Intelligence Grid')
    st.dataframe(rows('SELECT id,village,survey_no,holder_name,record_type,status,version FROM land_records ORDER BY created_at DESC'),use_container_width=True)
with tabs[1]:
    st.subheader('Forensic Trust Engine')
    st.dataframe(rows('SELECT id,case_ref,filename,sha256,acquired_by,acquired_at FROM evidence_items ORDER BY acquired_at DESC'),use_container_width=True)
with tabs[2]:
    st.subheader('GeoSecure Maharashtra')
    st.caption('Only authorized cadastral layers may be treated as official parcel boundaries.')
    st.dataframe(rows('SELECT id,parcel_code,centroid_lat,centroid_lon,source_label FROM land_parcels'),use_container_width=True)
with tabs[3]:
    st.subheader('MahaLand Citizen Connect')
    st.dataframe(rows('SELECT id,applicant,service_type,status,created_at FROM service_requests ORDER BY created_at DESC'),use_container_width=True)
    st.dataframe(rows('SELECT id,applicant,category,status,created_at FROM grievances ORDER BY created_at DESC'),use_container_width=True)
with tabs[4]:
    st.subheader('State Land Governance Command Centre')
    valid,count,message=verify_ledger()
    st.metric('Ledger events verified',count)
    st.success(message) if valid else st.error(message)
    st.dataframe(rows('SELECT actor,role,action,entity_type,entity_id,created_at FROM audit_events ORDER BY created_at DESC LIMIT 100'),use_container_width=True)
st.warning('Prototype only: not an official Government of Maharashtra service. No official land database/API is connected.')

with tabs[5]:
    st.subheader('Fraud Prevention & Detection Engine')
    st.caption('Explainable rule-based screening. Risk flags are not proof of fraud and do not automatically reject applications.')
    fraud_total = rows('SELECT COUNT(*) AS n FROM fraud_assessments')[0]['n']
    fraud_pending = rows("SELECT COUNT(*) AS n FROM fraud_assessments WHERE review_status='pending'")[0]['n']
    fraud_high = rows("SELECT COUNT(*) AS n FROM fraud_assessments WHERE level IN ('high','critical')")[0]['n']
    fcols = st.columns(3)
    fcols[0].metric('Total Screenings', fraud_total)
    fcols[1].metric('Pending Officer Review', fraud_pending)
    fcols[2].metric('High / Critical Flags', fraud_high)
    fraud_rows = rows('SELECT id,village,survey_no,applicant,score,level,review_status,created_at FROM fraud_assessments ORDER BY score DESC,created_at DESC LIMIT 200')
    st.dataframe(fraud_rows, use_container_width=True)
    st.info('Assessment endpoints: POST /api/v1/fraud/prevention-check and POST /api/v1/fraud/assessments. Review: POST /api/v1/fraud/assessments/{id}/review. See /docs.')
