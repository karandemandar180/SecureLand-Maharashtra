"""Centralized 58-report catalogue for the SecureLand legacy SQLite prototype.
Reports are generated from existing local tables only; unavailable datasets return an empty report.
"""
from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
import sqlite3, io
import pandas as pd

REPORT_GROUPS = {
"Land Records / जमीन अभिलेख": [
("R001","7/12 Extract Report","७/१२ उतारा अहवाल","land_records"),
("R002","8A Extract Report","८अ उतारा अहवाल","land_records"),
("R003","Property Card Report","मालमत्ता पत्रक अहवाल","land_records"),
("R004","Land Ownership History","जमीन मालकी इतिहास","land_records"),
("R005","Land Record Modification","जमीन नोंद बदल अहवाल","land_records"),
("R006","Village Land Records Summary","गावनिहाय जमीन नोंदी","land_records"),
("R007","Survey Number-wise Report","सर्वे क्रमांकनिहाय अहवाल","land_records"),
("R008","Land Record Verification","जमीन नोंद पडताळणी","integrity_logs"),
],
"Mutation / फेरफार": [
("R009","Mutation Application Report","फेरफार अर्ज अहवाल","mutation_applications"),
("R010","Pending Mutation Report","प्रलंबित फेरफार अहवाल","mutation_applications"),
("R011","Approved Mutation Report","मंजूर फेरफार अहवाल","mutation_applications"),
("R012","Rejected Mutation Report","नामंजूर फेरफार अहवाल","mutation_applications"),
("R013","Mutation Delay Report","फेरफार विलंब अहवाल","mutation_applications"),
("R014","Mutation History Report","फेरफार इतिहास","mutation_applications"),
("R015","Objection and Appeal Report","हरकत व अपील अहवाल","objections"),
],
"Digital Forensics / डिजिटल फॉरेन्सिक्स": [
("R016","Digital Evidence Collection","डिजिटल पुरावा संकलन","evidence"),
("R017","SHA-256 Hash Verification","SHA-256 हॅश पडताळणी","evidence"),
("R018","Evidence Integrity Report","पुरावा अखंडता अहवाल","evidence"),
("R019","Chain of Custody Report","पुरावा हस्तांतरण साखळी","custody_events"),
("R020","Document Tampering Analysis","दस्तऐवज छेडछाड विश्लेषण","tool_results"),
("R021","Forensic Investigation Report","फॉरेन्सिक तपास अहवाल","tool_results"),
("R022","Evidence Access History","पुरावा प्रवेश इतिहास","audit_log"),
("R023","Forensic Case Summary","फॉरेन्सिक केस सारांश","evidence"),
],
"AI Intelligence / कृत्रिम बुद्धिमत्ता": [
("R024","AI Land Risk Assessment","AI जमीन जोखीम मूल्यांकन","fraud_risk_logs"),
("R025","Suspicious Mutation Alerts","संशयास्पद फेरफार सूचना","fraud_risk_logs"),
("R026","Duplicate Land Record Detection","दुबार जमीन नोंद शोध","land_records"),
("R027","Document Anomaly Report","दस्तऐवज विसंगती अहवाल","tool_results"),
("R028","Historical Record Comparison","ऐतिहासिक नोंद तुलना","integrity_logs"),
("R029","Marathi OCR Extraction","मराठी OCR निष्कर्ष","tool_results"),
("R030","AI Risk Trend Analysis","AI जोखीम कल विश्लेषण","fraud_risk_logs"),
],
"GIS / भौगोलिक माहिती": [
("R031","Land Parcel Mapping","जमीन भूखंड नकाशा","land_parcels"),
("R032","Village Boundary Report","गाव सीमा अहवाल","geo_admin_units"),
("R033","Disputed Land GIS Report","वादग्रस्त जमीन GIS अहवाल","land_parcels"),
("R034","Field Survey Report","क्षेत्रीय सर्वेक्षण अहवाल","field_observations"),
("R035","Satellite Change Detection","उपग्रह बदल निरीक्षण","geo_alerts"),
("R036","Land Encroachment Indicators","अतिक्रमण संकेत अहवाल","geo_alerts"),
],
"Citizen Services / नागरिक सेवा": [
("R037","Citizen Application Report","नागरिक अर्ज अहवाल","service_requests"),
("R038","Grievance Report","तक्रार अहवाल","grievances"),
("R039","Citizen Service Status","नागरिक सेवा स्थिती","service_requests"),
("R040","Application Disposal Report","अर्ज निकाली अहवाल","service_requests"),
("R041","Citizen Notification Report","नागरिक सूचना अहवाल","notifications"),
("R042","Citizen Service Performance","नागरिक सेवा कामगिरी","service_requests"),
],
"Government Administration / शासकीय प्रशासन": [
("R043","Talathi Workload Report","तलाठी कामकाज अहवाल","audit_log"),
("R044","Tahsildar Approval Report","तहसीलदार मंजुरी अहवाल","mutation_applications"),
("R045","District Administration Report","जिल्हा प्रशासन अहवाल","geo_admin_units"),
("R046","Taluka Administration Report","तालुका प्रशासन अहवाल","geo_admin_units"),
("R047","Village-wise Work Report","गावनिहाय कामकाज अहवाल","land_records"),
("R048","SLA Compliance Report","SLA अनुपालन अहवाल","service_requests"),
("R049","Pending Work Report","प्रलंबित कामकाज अहवाल","mutation_applications"),
("R050","State Governance Summary","राज्य प्रशासन सारांश","land_records"),
],
"Security & Audit / सुरक्षा व लेखापरीक्षण": [
("R051","User Login History","वापरकर्ता लॉगिन इतिहास","audit_log"),
("R052","Failed Login Report","अयशस्वी लॉगिन अहवाल","audit_log"),
("R053","Role and Permission Report","भूमिका व परवानगी अहवाल","users"),
("R054","System Audit Trail","सिस्टम ऑडिट ट्रेल","audit_log"),
("R055","Ledger Verification Report","लेजर पडताळणी अहवाल","blockchain_ledger"),
("R056","Data Backup Report","डेटा बॅकअप अहवाल","audit_log"),
("R057","Security Incident Report","सुरक्षा घटना अहवाल","audit_log"),
("R058","Database Activity Report","डेटाबेस क्रियाकलाप अहवाल","audit_log"),
],
}

# Allowlisted table-to-query map. Only tables from the local SecureLand prototype are queried.
LEGACY_TABLES = {"land_records","evidence","custody_events","tool_results","audit_log","integrity_logs","fraud_risk_logs","blockchain_ledger"}
STATE_TABLES = {"mutation_applications","objections","land_parcels","geo_admin_units","field_observations","geo_alerts","service_requests","grievances","notifications","users"}

def _connect(db_path):
    c=sqlite3.connect(str(db_path)); c.row_factory=sqlite3.Row; return c

def _table_exists(c, table):
    return c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(table,)).fetchone() is not None

def get_report_catalog():
    return [{"group":g,"id":rid,"title_en":en,"title_mr":mr,"source_table":tbl} for g,items in REPORT_GROUPS.items() for rid,en,mr,tbl in items]

def generate_report(report_id, db_path, start_date=None, end_date=None, keyword=None, generated_by="current SecureLand session"):
    item=next((x for x in get_report_catalog() if x['id']==report_id),None)
    if not item: raise ValueError("Unknown report ID")
    table=item['source_table']
    allowed=LEGACY_TABLES|STATE_TABLES
    if table not in allowed: raise ValueError("Report source is not allowed")
    with _connect(db_path) as c:
        if not _table_exists(c,table): df=pd.DataFrame()
        else:
            cols=[r[1] for r in c.execute(f'PRAGMA table_info("{table}")').fetchall()]
            # Filter by a recognized timestamp column when present.
            date_col=next((x for x in ('created_at','timestamp','collected_at','analyzed_at','created_on') if x in cols),None)
            sql=f'SELECT * FROM "{table}"'
            params=[]; clauses=[]
            if date_col and start_date:
                clauses.append(f'date("{date_col}") >= date(?)'); params.append(str(start_date))
            if date_col and end_date:
                clauses.append(f'date("{date_col}") <= date(?)'); params.append(str(end_date))
            if clauses: sql+=' WHERE '+' AND '.join(clauses)
            sql+=' ORDER BY rowid DESC LIMIT 5000'
            df=pd.read_sql_query(sql,c,params=params)
            if keyword and not df.empty:
                mask=df.astype(str).apply(lambda col: col.str.contains(str(keyword),case=False,na=False)).any(axis=1)
                df=df[mask]
    metadata={"report_id":report_id,"report_title":item['title_en'],"report_title_mr":item['title_mr'],"generated_at":datetime.now(timezone.utc).isoformat(timespec='seconds'),"generated_by":str(generated_by),"source_table":table,"row_count":len(df),"filters":{"start_date":start_date,"end_date":end_date,"keyword":keyword}}
    return metadata,df

def export_csv(df): return df.to_csv(index=False).encode('utf-8-sig')
def export_excel(metadata,df):
    out=io.BytesIO()
    with pd.ExcelWriter(out,engine='openpyxl') as w:
        pd.DataFrame([metadata]).to_excel(w,index=False,sheet_name='Report Metadata')
        df.to_excel(w,index=False,sheet_name='Report Data')
    return out.getvalue()
def export_pdf(metadata,df):
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import mm
    out=io.BytesIO(); doc=SimpleDocTemplate(out,pagesize=landscape(A4),rightMargin=12*mm,leftMargin=12*mm,topMargin=12*mm,bottomMargin=12*mm)
    styles=getSampleStyleSheet(); story=[Paragraph('SecureLand – '+metadata['report_title'],styles['Title']),Paragraph('Generated: '+metadata['generated_at']+' | Generated by: '+metadata['generated_by'],styles['Normal']),Paragraph('Source: '+metadata['source_table']+' | Records: '+str(metadata['row_count']),styles['Normal']),Spacer(1,8)]
    if df.empty: story.append(Paragraph('No records found for the selected filters.',styles['Normal']))
    else:
        view=df.head(100).fillna('').astype(str); data=[list(view.columns)]+view.values.tolist()
        data=[[str(v)[:55] for v in row] for row in data]
        t=Table(data,repeatRows=1); t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#15334D')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.25,colors.grey),('FONTSIZE',(0,0),(-1,-1),7),('VALIGN',(0,0),(-1,-1),'TOP')]))
        story.append(t)
        if len(df)>100: story.append(Paragraph('PDF preview limited to first 100 rows. Export Excel/CSV for the complete result.',styles['Italic']))
    story.append(Spacer(1,10)); story.append(Paragraph('Prototype report. Verify source records and authority before official use.',styles['Italic']))
    doc.build(story); return out.getvalue()
