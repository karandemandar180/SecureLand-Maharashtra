from __future__ import annotations
import hashlib, json, uuid
from pathlib import Path
from fastapi import FastAPI, Header, HTTPException, UploadFile, File, Form
from pydantic import BaseModel, Field
from .db import init_db, connect, rows
from .security import allowed, audit, append_ledger, verify_ledger
from .advanced_features import router as advanced_features_router
from .fraud_api import router as fraud_router

app=FastAPI(title='SecureLand State Innovation API',version='0.2.0',description='Development prototype; not an official government service.')
app.include_router(advanced_features_router)
app.include_router(fraud_router)
@app.on_event('startup')
def startup(): init_db()

def guard(role, permission):
    if not allowed(role,permission): raise HTTPException(403,detail='Permission denied')
def actor_info(x_actor: str|None, x_role: str|None):
    return (x_actor or 'prototype-user', x_role or 'Citizen')
class LandIn(BaseModel):
    village:str=Field(min_length=1); survey_no:str=Field(min_length=1); holder_name:str=''; record_type:str='7/12'; unit_id:str|None=None; record:dict={}
class MutationIn(BaseModel):
    land_record_id:str|None=None; applicant:str; mutation_type:str; details:str; assigned_unit_id:str|None=None
class GrievanceIn(BaseModel):
    applicant:str; category:str; description:str; unit_id:str|None=None
class ObservationIn(BaseModel):
    parcel_id:str|None=None; observation:str; latitude:float|None=None; longitude:float|None=None
class ServiceIn(BaseModel):
    applicant:str; service_type:str; details:str; unit_id:str|None=None

@app.get('/health')
def health(): return {'status':'ok','service':'SecureLand State Innovation API','mode':'prototype'}
@app.get('/api/v1/modules')
def modules():
    return {'modules':['Maharashtra Land Intelligence Grid','SecureLand Forensic Trust Engine','GeoSecure Maharashtra','MahaLand Citizen Connect','State Land Governance Command Centre','Digital Mutation Notice System','Land Dispute Intelligence','Talathi Mobile Offline Sync','Government Integration Gateway','Disaster & Encroachment Monitoring','Fraud Prevention & Detection Engine']}
@app.post('/api/v1/land-records')
def create_land(data:LandIn,x_actor:str|None=Header(None),x_role:str|None=Header(None)):
    actor,role=actor_info(x_actor,x_role); guard(role,'land:create')
    rid=str(uuid.uuid4())
    with connect() as c: c.execute('INSERT INTO land_records(id,unit_id,village,survey_no,holder_name,record_type,record_json) VALUES(?,?,?,?,?,?,?)',(rid,data.unit_id,data.village,data.survey_no,data.holder_name,data.record_type,json.dumps(data.record,ensure_ascii=False)))
    append_ledger('LAND_RECORD_CREATED',rid,data.model_dump()); audit(actor,role,'create','land_record',rid)
    return {'id':rid,'status':'created'}
@app.get('/api/v1/land-records')
def list_land(village:str|None=None,x_actor:str|None=Header(None),x_role:str|None=Header(None)):
    actor,role=actor_info(x_actor,x_role); guard(role,'land:read')
    return rows('SELECT id,unit_id,village,survey_no,holder_name,record_type,status,version,created_at FROM land_records WHERE village=?' if village else 'SELECT id,unit_id,village,survey_no,holder_name,record_type,status,version,created_at FROM land_records', (village,) if village else ())
@app.post('/api/v1/mutations')
def create_mutation(data:MutationIn,x_actor:str|None=Header(None),x_role:str|None=Header(None)):
    actor,role=actor_info(x_actor,x_role); guard(role,'citizen:create')
    mid=str(uuid.uuid4())
    with connect() as c: c.execute('INSERT INTO mutation_applications(id,land_record_id,applicant,mutation_type,details,assigned_unit_id) VALUES(?,?,?,?,?,?)',(mid,data.land_record_id,data.applicant,data.mutation_type,data.details,data.assigned_unit_id))
    append_ledger('MUTATION_SUBMITTED',mid,data.model_dump()); audit(actor,role,'submit','mutation',mid)
    return {'id':mid,'status':'submitted'}
@app.get('/api/v1/intelligence/risk-alerts')
def risk_alerts(x_actor:str|None=Header(None),x_role:str|None=Header(None)):
    actor,role=actor_info(x_actor,x_role); guard(role,'land:read')
    return rows('SELECT * FROM risk_assessments ORDER BY score DESC')
@app.post('/api/v1/forensics/evidence')
async def evidence_intake(case_ref:str=Form(...),acquired_by:str=Form(...),file:UploadFile=File(...),x_actor:str|None=Header(None),x_role:str|None=Header(None)):
    actor,role=actor_info(x_actor,x_role); guard(role,'forensics:intake')
    content=await file.read(); digest=hashlib.sha256(content).hexdigest(); eid=str(uuid.uuid4())
    root=Path(__file__).resolve().parent/'storage'; root.mkdir(exist_ok=True); path=root/f'{eid}.bin'; path.write_bytes(content)
    with connect() as c:
        c.execute('INSERT INTO evidence_items(id,case_ref,filename,sha256,storage_path,acquired_by,metadata_json) VALUES(?,?,?,?,?,?,?)',(eid,case_ref,file.filename or 'evidence.bin',digest,str(path),acquired_by,json.dumps({'content_type':file.content_type})))
        c.execute('INSERT INTO custody_events(id,evidence_id,action,actor,notes) VALUES(?,?,?,?,?)',(str(uuid.uuid4()),eid,'ACQUIRED',acquired_by,'Initial evidence intake'))
    append_ledger('EVIDENCE_ACQUIRED',eid,{'sha256':digest,'case_ref':case_ref}); audit(actor,role,'intake','evidence',eid,{'sha256':digest})
    return {'evidence_id':eid,'sha256':digest,'status':'stored','note':'Prototype storage; production requires encryption, immutable retention and access controls.'}
@app.post('/api/v1/forensics/verify-hash/{evidence_id}')
def verify_evidence(evidence_id:str,x_actor:str|None=Header(None),x_role:str|None=Header(None)):
    actor,role=actor_info(x_actor,x_role); guard(role,'forensics:verify')
    item=rows('SELECT * FROM evidence_items WHERE id=?',(evidence_id,))
    if not item: raise HTTPException(404,'Evidence not found')
    p=Path(item[0]['storage_path']); actual=hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else 'MISSING'
    ok=actual==item[0]['sha256']; audit(actor,role,'verify_hash','evidence',evidence_id,{'valid':ok})
    return {'evidence_id':evidence_id,'valid':ok,'expected_sha256':item[0]['sha256'],'actual_sha256':actual}
@app.get('/api/v1/geo/parcels')
def parcels(x_actor:str|None=Header(None),x_role:str|None=Header(None)):
    actor,role=actor_info(x_actor,x_role); guard(role,'land:read')
    return rows('SELECT * FROM land_parcels')
@app.post('/api/v1/geo/observations')
def observation(data:ObservationIn,x_actor:str|None=Header(None),x_role:str|None=Header(None)):
    actor,role=actor_info(x_actor,x_role); guard(role,'geo:observe')
    oid=str(uuid.uuid4())
    with connect() as c: c.execute('INSERT INTO field_observations(id,parcel_id,officer,observation,latitude,longitude) VALUES(?,?,?,?,?,?)',(oid,data.parcel_id,actor,data.observation,data.latitude,data.longitude))
    append_ledger('FIELD_OBSERVATION',oid,data.model_dump()); audit(actor,role,'create','field_observation',oid)
    return {'id':oid,'status':'recorded'}
@app.post('/api/v1/citizen/requests')
def service_request(data:ServiceIn,x_actor:str|None=Header(None),x_role:str|None=Header(None)):
    actor,role=actor_info(x_actor,x_role); guard(role,'citizen:create')
    rid=str(uuid.uuid4())
    with connect() as c: c.execute('INSERT INTO service_requests(id,applicant,service_type,details,unit_id) VALUES(?,?,?,?,?)',(rid,data.applicant,data.service_type,data.details,data.unit_id))
    append_ledger('CITIZEN_REQUEST',rid,data.model_dump()); audit(actor,role,'submit','service_request',rid)
    return {'id':rid,'status':'submitted'}
@app.post('/api/v1/grievances')
def grievance(data:GrievanceIn,x_actor:str|None=Header(None),x_role:str|None=Header(None)):
    actor,role=actor_info(x_actor,x_role); guard(role,'citizen:create')
    gid=str(uuid.uuid4())
    with connect() as c: c.execute('INSERT INTO grievances(id,applicant,category,description,unit_id) VALUES(?,?,?,?,?)',(gid,data.applicant,data.category,data.description,data.unit_id))
    append_ledger('GRIEVANCE_CREATED',gid,data.model_dump()); audit(actor,role,'submit','grievance',gid)
    return {'id':gid,'status':'open'}
@app.get('/api/v1/governance/summary')
def governance_summary(x_actor:str|None=Header(None),x_role:str|None=Header(None)):
    actor,role=actor_info(x_actor,x_role)
    if not any(allowed(role,p) for p in ['dashboard:village','dashboard:taluka','dashboard:district','dashboard:state','*']): raise HTTPException(403,'Permission denied')
    return {'land_records':rows('SELECT COUNT(*) AS count FROM land_records')[0]['count'],'mutations_pending':rows("SELECT COUNT(*) AS count FROM mutation_applications WHERE status NOT IN ('approved','rejected')")[0]['count'],'open_grievances':rows("SELECT COUNT(*) AS count FROM grievances WHERE status='open'")[0]['count'],'evidence_items':rows('SELECT COUNT(*) AS count FROM evidence_items')[0]['count'],'risk_alerts_pending':rows("SELECT COUNT(*) AS count FROM risk_assessments WHERE review_status='pending'")[0]['count']}
@app.get('/api/v1/ledger/verify')
def ledger_verify(x_actor:str|None=Header(None),x_role:str|None=Header(None)):
    actor,role=actor_info(x_actor,x_role); guard(role,'ledger:verify')
    valid,count,message=verify_ledger(); return {'valid':valid,'checked_count':count,'message':message}
