"""SecureLand Maharashtra integrated prototype dashboard.
Run: streamlit run secureland_integrated.py
This is not an official government service or a legally authoritative land record system.
"""
import os, hmac, json, traceback
import pandas as pd
import streamlit as st
import database as db
import governance as gov
import integrated_extensions as ext
from forensics import tool_availability, run_applicable_tools

st.set_page_config(page_title='SecureLand Maharashtra',page_icon='🏛️',layout='wide')
db.init_db(); db.init_new_modules(); gov.init_governance(); ext.init_extensions()
st.title('🏛️ SecureLand Maharashtra')
st.caption('Integrated Digital Land Governance • Cybersecurity • Digital Forensics • Audit')
st.warning('DEMO / RESEARCH PROTOTYPE. Not an official Maharashtra Government portal. Do not upload Aadhaar, bank details, confidential citizen data or real case evidence without approved security controls.')
ROLES=['Citizen','Talathi','Tahsildar','Admin']
def secret(k):
    try: v=st.secrets.get(k,'')
    except Exception: v=''
    return str(v or os.getenv(k,'')).strip()
if not st.session_state.get('auth'):
    st.sidebar.header('Secure Login')
    role=st.sidebar.selectbox('Role',ROLES); password=st.sidebar.text_input('Password',type='password')
    if st.sidebar.button('Login'):
        expected=secret('SECURELAND_'+role.upper()+'_PASSWORD')
        if expected and password and hmac.compare_digest(password,expected):
            st.session_state.update(auth=True,role=role,actor=role); db.add_audit(role,'LOGIN','Integrated portal'); st.rerun()
        st.sidebar.error('Invalid credentials or secret not configured.')
    st.sidebar.caption('Configure four separate secrets: SECURELAND_CITIZEN_PASSWORD, SECURELAND_TALATHI_PASSWORD, SECURELAND_TAHSILDAR_PASSWORD and SECURELAND_ADMIN_PASSWORD. No default passwords are enabled.')
    st.info('Login required. No default passwords.'); st.stop()
role=st.session_state.role; actor=st.session_state.actor
st.sidebar.success(f'Role: {role}')
if st.sidebar.button('Logout'):
    db.add_audit(actor,'LOGOUT','Integrated portal')
    for k in ['auth','role','actor']: st.session_state.pop(k,None)
    st.rerun()

tabs=st.tabs(['Overview','Land & GIS','Mutation','Grievances','Documents','Forensics','Integrity & Ledger','AI Risk','Integrations','Security & Backup','Audit & Tests','Module Catalogue'])
# Overview
with tabs[0]:
    st.subheader('System Overview')
    counts=gov.dashboard_counts(); extra=db.get_dashboard_summary()
    cols=st.columns(4)
    for i,(label,key) in enumerate([('Land records','land_records'),('Mutation applications','mutation_applications'),('Grievances','grievances'),('Evidence files','evidence')]): cols[i].metric(label,counts.get(key,0))
    cols=st.columns(4)
    for i,(label,key) in enumerate([('Documents','document_register'),('Audit events','audit_log'),('Ledger entries','blockchain_ledger'),('Forensic tool runs','tool_results')]): cols[i].metric(label,extra.get(key,0))
    st.info('Counts are local prototype data, not official government statistics.')
# Land/GIS
with tabs[1]:
    st.subheader('Land Register & GIS')
    if role in ['Admin','Talathi','Tahsildar']:
        with st.form('land_create'):
            a,b,c=st.columns(3); village=a.text_input('Village'); owner=b.text_input('Recorded owner (demo)'); survey=c.text_input('Survey/Gat number')
            add=st.form_submit_button('Create prototype record')
        if add:
            if all(x.strip() for x in [village,owner,survey]):
                rid,digest=db.add_land_record(village.strip(),owner.strip(),survey.strip(),actor); db.add_ledger_entry(rid,created_by=actor); st.success(f'Record #{rid} created. SHA-256 {digest}')
            else: st.error('All fields required.')
    records=db.get_land_records(); st.dataframe(records,use_container_width=True,hide_index=True) if not records.empty else st.info('No records.')
    if not records.empty:
        rid=st.selectbox('Select record for GIS',records['id'].astype(int).tolist())
        with st.form('gis_form'):
            a,b,c=st.columns(3); district=a.text_input('District'); taluka=b.text_input('Taluka'); village2=c.text_input('Village')
            d,e=st.columns(2); lat=d.number_input('Latitude',format='%.6f',value=17.6805); lon=e.number_input('Longitude',format='%.6f',value=74.0183)
            notes=st.text_input('Location notes'); save=st.form_submit_button('Save GIS point')
        if save:
            try: st.success(f'GIS point saved #{ext.save_gis(rid,district,taluka,village2,lat,lon,notes)}')
            except Exception as e: st.error(str(e))
    points=ext.get_gis()
    if points:
        st.dataframe(pd.DataFrame(points),use_container_width=True,hide_index=True)
        st.map(pd.DataFrame([{'lat':p['latitude'],'lon':p['longitude']} for p in points]))
    st.caption('GIS points are manually entered demo coordinates, not cadastral/survey-verified boundaries.')
# Mutation
with tabs[2]:
    st.subheader('Mutation / फेरफार')
    if role=='Citizen':
        with st.form('mutation'):
            a,b,c=st.columns(3); name=a.text_input('Applicant'); contact=b.text_input('Contact optional'); district=c.text_input('District')
            d,e,f=st.columns(3); taluka=d.text_input('Taluka'); village=e.text_input('Village'); survey=f.text_input('Survey/Gat')
            typ=st.selectbox('Type',['Inheritance','Sale','Partition','Mortgage','Correction','Other']); detail=st.text_area('Details (no sensitive ID)'); ok=st.form_submit_button('Submit application')
        if ok:
            if all(x.strip() for x in [name,district,taluka,village,survey,detail]): st.success(gov.create_mutation(name,contact,district,taluka,village,survey,typ,detail))
            else: st.error('Complete required fields.')
        track=st.text_input('Track by exact applicant name')
        if track: st.dataframe(pd.DataFrame([x for x in gov.list_mutations() if x['applicant'].casefold()==track.casefold()]),use_container_width=True)
    else:
        rows=gov.list_mutations(); st.dataframe(pd.DataFrame(rows),use_container_width=True) if rows else st.info('No applications')
        if rows:
            item=st.selectbox('Application ID',[x['id'] for x in rows]); status=st.selectbox('Status',['UNDER_REVIEW','CLARIFICATION_REQUIRED','RECOMMENDED','APPROVED','REJECTED']); note=st.text_area('Officer remarks')
            if st.button('Update mutation'):
                if status in ['APPROVED','REJECTED'] and role not in ['Tahsildar','Admin']: st.error('Final decision restricted to Tahsildar/Admin role.')
                else: gov.update_mutation(item,status,actor,note); st.success('Updated'); st.rerun()
# Grievances
with tabs[3]:
    st.subheader('Citizen Grievances')
    if role=='Citizen':
        with st.form('grievance'):
            name=st.text_input('Name'); contact=st.text_input('Contact optional'); category=st.selectbox('Category',['Record correction','Mutation delay','Document access','Fraud suspicion','Portal issue','Other']); subject=st.text_input('Subject'); desc=st.text_area('Description'); ok=st.form_submit_button('Register grievance')
        if ok:
            if name.strip() and subject.strip() and desc.strip(): st.success(gov.create_grievance(name,contact,category,subject,desc))
            else: st.error('Required fields missing.')
    else:
        rows=gov.list_grievances(); st.dataframe(pd.DataFrame(rows),use_container_width=True) if rows else st.info('No grievances')
        if rows:
            gid=st.selectbox('Grievance ID',[x['id'] for x in rows]); status=st.selectbox('Grievance status',['IN_PROGRESS','AWAITING_CITIZEN','RESOLVED','CLOSED']); note=st.text_area('Resolution')
            if st.button('Update grievance'): gov.update_grievance(gid,status,actor,note); st.success('Updated'); st.rerun()
# Documents
with tabs[4]:
    st.subheader('Document Register / Hash')
    if role in ['Admin','Talathi','Tahsildar']:
        with st.form('document'):
            ref=st.text_input('Reference'); dtype=st.selectbox('Type',['Supporting document','Order','Notice','Inspection report','Other']); title=st.text_input('Title'); upload=st.file_uploader('Non-sensitive demo file'); ok=st.form_submit_button('Register')
        if ok and ref.strip() and title.strip() and upload:
            did,digest=gov.add_document(ref,dtype,title,upload.name,upload.getvalue(),actor); st.success(f'Document #{did} SHA-256 {digest}')
    with gov.db() as c: docs=pd.read_sql_query('SELECT * FROM document_register ORDER BY id DESC',c)
    st.dataframe(docs,use_container_width=True,hide_index=True) if not docs.empty else st.info('No documents.')
# Forensics
with tabs[5]:
    st.subheader('Digital Evidence & Chain of Custody')
    st.write('Tool availability:',tool_availability())
    if role in ['Admin','Talathi','Tahsildar']:
        with st.form('evidence'):
            file=st.file_uploader('Upload test evidence'); case=st.text_input('Case reference'); note=st.text_area('Notes'); ok=st.form_submit_button('Acquire evidence')
        if ok and file:
            eid,path,digest=db.add_evidence(file.name,file.getvalue(),case,actor,note); st.success(f'Evidence #{eid}; SHA-256 {digest}')
    evidence=db.list_evidence(); st.dataframe(pd.DataFrame(evidence),use_container_width=True) if evidence else st.info('No evidence.')
    if evidence and role in ['Admin','Talathi','Tahsildar']:
        eid=st.selectbox('Evidence ID',[x['evidence_id'] for x in evidence]); result=db.verify_evidence(eid); st.json(result)
        action=st.selectbox('Custody action',['TRANSFERRED','RECEIVED','EXAMINATION_STARTED','SEALED','RELEASED']); note=st.text_input('Custody note')
        if st.button('Add custody event'): db.add_custody_event(eid,action,actor,note); st.success('Custody event added')
        st.dataframe(db.get_custody(eid),use_container_width=True)
        if st.button('Run available forensic tools'):
            ev=db.get_evidence(eid); st.json(run_applicable_tools(eid,ev['filepath'],actor))
# Integrity ledger
with tabs[6]:
    st.subheader('SHA-256 Integrity & Hash-linked Ledger')
    records=db.get_land_records()
    if not records.empty:
        rid=st.selectbox('Land record ID',records['id'].astype(int).tolist(),key='integrity_rid')
        if st.button('Verify record hash'): st.json(db.verify_land_record_integrity(rid))
        if st.button('Create ledger snapshot'): st.json(db.add_ledger_entry(rid,created_by=actor))
    if st.button('Verify entire ledger chain'): st.json(db.verify_ledger_chain())
    st.dataframe(db.get_ledger_history(),use_container_width=True)
# AI Risk
with tabs[7]:
    st.subheader('AI / Fraud Risk Triage')
    st.caption('Current implementation is explainable rule-based scoring, not a trained AI model. It never changes ownership or decides applications.')
    records=db.get_land_records()
    if not records.empty:
        rid=st.selectbox('Record to analyze',records['id'].astype(int).tolist(),key='risk_rid')
        if st.button('Run risk triage'): st.json(ext.ai_risk_explanation(rid))
    st.dataframe(db.get_risk_summary(),use_container_width=True)
# integrations
with tabs[8]:
    st.subheader('Government / 7-12 / 8A / Property Card / eSign / Notification adapters')
    st.warning('Live official integrations are not active. Connect only with written authorization, official API documentation, credentials and legal approvals.')
    st.write('Available adapters: 7/12 and 8A placeholder; Property Card placeholder; Government API event log; eSign request queue; SMS/Email notification queue.')
    with st.form('integration_log'):
        provider=st.selectbox('Adapter',['MahaBhulekh (not connected)','7/12 service (not connected)','8A service (not connected)','Property Card (not connected)']); op=st.text_input('Operation'); detail=st.text_area('Notes'); ok=st.form_submit_button('Log integration status')
    if ok: ext.log_integration(provider,op,'NOT_CONNECTED',detail); st.success('Status logged; no external API call was made.')
    with st.form('esign'):
        ref=st.text_input('eSign reference'); signer=st.text_input('Signer'); note=st.text_input('eSign note'); es=st.form_submit_button('Create eSign placeholder')
    if es and ref and signer: st.success(f'Placeholder request #{ext.request_esign(ref,signer,note)} created; no signature performed.')
    with st.form('notify'):
        recipient=st.text_input('Recipient identifier'); channel=st.selectbox('Channel',['IN_APP','SMS','EMAIL']); message=st.text_area('Message'); nq=st.form_submit_button('Queue notification')
    if nq and recipient and message: st.success(f'Queued #{ext.queue_notification(recipient,channel,message)}; no message sent.')
    st.dataframe(pd.DataFrame(ext.integration_status()),use_container_width=True)
    st.dataframe(pd.DataFrame(ext.get_notifications()),use_container_width=True)
# security backup
with tabs[9]:
    st.subheader('Security, MFA readiness, PostgreSQL readiness & Disaster Recovery')
    st.write('MFA: schema/readiness only; TOTP enrollment and recovery codes not implemented. PostgreSQL: migration-ready planning only; active database is SQLite.')
    st.json(ext.check_database())
    if role=='Admin' and st.button('Create database backup'): st.json(ext.make_backup())
    st.dataframe(pd.DataFrame(ext.backup_history()),use_container_width=True)
    with gov.db() as c: errors=pd.read_sql_query('SELECT * FROM system_errors ORDER BY id DESC',c)
    st.dataframe(errors,use_container_width=True)
# audit tests
with tabs[10]:
    st.subheader('Audit Trail & Automated Test')
    if role=='Admin': st.dataframe(db.get_audit_log(),use_container_width=True)
    else: st.info('Full audit trail is Admin-only.')
    if st.button('Run quick system checks'):
        checks={'database':ext.check_database(),'ledger':db.verify_ledger_chain(),'land_records':len(db.get_land_records()),'evidence_records':len(db.list_evidence())}
        st.json(checks)
# catalogue
with tabs[11]:
    st.subheader('Complete 37-module catalogue')
    catalog=ext.module_catalog(); st.dataframe(pd.DataFrame(catalog,columns=['No.','Module','Current implementation / limitation']),use_container_width=True,hide_index=True)
    st.caption('Catalogue entries distinguish implemented prototype features from placeholders and planned production integrations.')

st.divider(); st.caption('SecureLand Maharashtra prototype • CyberBridge Digital Solutions • Not an official government service')
