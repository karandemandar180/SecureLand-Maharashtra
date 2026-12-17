from __future__ import annotations
import json, uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field
from .db import connect, rows
from .security import allowed, audit, append_ledger

router = APIRouter(prefix='/api/v1', tags=['Advanced State Features'])

def auth(actor, role, permission):
    actor = actor or 'prototype-user'; role = role or 'Citizen'
    if not allowed(role, permission): raise HTTPException(403, 'Permission denied')
    return actor, role

def record_event(actor, role, action, kind, rid, payload):
    audit(actor, role, action, kind, rid, payload)
    append_ledger(kind.upper() + '_' + action.upper(), rid, payload)

class NoticeIn(BaseModel):
    mutation_id: str
    notice_no: str = Field(min_length=2, max_length=80)
    recipient: str
    notice_text: str
    response_due: str | None = None
class ObjectionIn(BaseModel):
    objector: str
    grounds: str
class DisputeIn(BaseModel):
    land_record_id: str | None = None
    village: str
    survey_no: str
    dispute_type: str
    case_ref: str | None = None
    details: str
class SyncItem(BaseModel):
    client_ref: str
    event_type: str
    data: dict = {}
class SyncBatch(BaseModel):
    device_id: str
    items: list[SyncItem] = Field(min_length=1, max_length=100)
class ConnectorIn(BaseModel):
    name: str
    system_code: str
    base_url: str | None = None
    auth_mode: str = 'pending_approval'
    notes: str | None = None
class IncidentIn(BaseModel):
    incident_type: str
    village: str
    survey_no: str | None = None
    description: str
    severity: str = 'medium'
    latitude: float | None = None
    longitude: float | None = None
    evidence_ref: str | None = None

# 1. Digital Mutation Notice & Objection workflow
@router.post('/mutation-notices')
def issue_notice(data: NoticeIn, x_actor: str | None = Header(None), x_role: str | None = Header(None)):
    actor, role = auth(x_actor, x_role, 'notice:manage')
    if not rows('SELECT id FROM mutation_applications WHERE id=?', (data.mutation_id,)):
        raise HTTPException(404, 'Mutation application not found')
    nid = str(uuid.uuid4())
    with connect() as c:
        c.execute('INSERT INTO mutation_notices(id,mutation_id,notice_no,recipient,notice_text,response_due) VALUES(?,?,?,?,?,?)', (nid,data.mutation_id,data.notice_no,data.recipient,data.notice_text,data.response_due))
    record_event(actor,role,'issue','mutation_notice',nid,data.model_dump())
    return {'id':nid,'notice_no':data.notice_no,'status':'issued','delivery':'in_app_record_only'}

@router.get('/mutation-notices')
def list_notices(mutation_id: str | None = None, x_actor: str | None = Header(None), x_role: str | None = Header(None)):
    actor, role = auth(x_actor, x_role, 'notice:manage' if (x_role or 'Citizen') != 'Citizen' else 'notice:read_own')
    if role == 'Citizen':
        if mutation_id:
            return rows('SELECT * FROM mutation_notices WHERE mutation_id=? AND recipient=? ORDER BY created_at DESC',(mutation_id, actor))
        return rows('SELECT * FROM mutation_notices WHERE recipient=? ORDER BY created_at DESC LIMIT 200',(actor,))
    if mutation_id:
        return rows('SELECT * FROM mutation_notices WHERE mutation_id=? ORDER BY created_at DESC',(mutation_id,))
    return rows('SELECT * FROM mutation_notices ORDER BY created_at DESC LIMIT 500')

@router.post('/mutation-notices/{notice_id}/objections')
def submit_objection(notice_id: str, data: ObjectionIn, x_actor: str | None = Header(None), x_role: str | None = Header(None)):
    actor, role = auth(x_actor, x_role, 'notice:object')
    if not rows('SELECT id FROM mutation_notices WHERE id=?',(notice_id,)): raise HTTPException(404,'Notice not found')
    oid=str(uuid.uuid4())
    with connect() as c: c.execute('INSERT INTO mutation_objections(id,notice_id,objector,grounds) VALUES(?,?,?,?)',(oid,notice_id,data.objector,data.grounds))
    record_event(actor,role,'submit','mutation_objection',oid,{'notice_id':notice_id,**data.model_dump()})
    return {'id':oid,'status':'received'}

@router.get('/mutation-notices/{notice_id}/objections')
def list_objections(notice_id: str, x_actor: str | None = Header(None), x_role: str | None = Header(None)):
    actor, role = auth(x_actor,x_role,'notice:manage')
    return rows('SELECT * FROM mutation_objections WHERE notice_id=? ORDER BY created_at',(notice_id,))

# 2. Land Dispute Intelligence (transparent rule-based triage, not legal adjudication)
@router.post('/disputes')
def create_dispute(data: DisputeIn, x_actor: str | None = Header(None), x_role: str | None = Header(None)):
    actor, role = auth(x_actor,x_role,'dispute:manage')
    risk = 'high' if any(w in (data.dispute_type+' '+data.details).lower() for w in ['multiple claim','forgery','duplicate','fraud','दुबार','बनावट','फसवणूक']) else 'review'
    did=str(uuid.uuid4())
    with connect() as c: c.execute('INSERT INTO land_disputes(id,land_record_id,village,survey_no,dispute_type,case_ref,details,risk_level,created_by) VALUES(?,?,?,?,?,?,?,?,?)',(did,data.land_record_id,data.village,data.survey_no,data.dispute_type,data.case_ref,data.details,risk,actor))
    record_event(actor,role,'create','land_dispute',did,{**data.model_dump(),'risk_level':risk})
    return {'id':did,'risk_level':risk,'status':'open','notice':'Risk flag is a triage aid; competent authority must review.'}

@router.get('/disputes/intelligence')
def dispute_intelligence(village: str | None = None, x_actor: str | None = Header(None), x_role: str | None = Header(None)):
    actor, role = auth(x_actor,x_role,'dispute:manage')
    sql='SELECT * FROM land_disputes'; params=()
    if village: sql+=' WHERE village=?'; params=(village,)
    sql+=' ORDER BY CASE risk_level WHEN \'high\' THEN 0 ELSE 1 END, created_at DESC'
    data=rows(sql,params)
    return {'total':len(data),'high_risk':sum(1 for d in data if d['risk_level']=='high'),'cases':data,'decision_policy':'human_review_only'}

# 3. Talathi offline-first sync queue. Client stores work locally; server receives queued batch.
@router.post('/mobile/sync')
def sync_mobile(data: SyncBatch, x_actor: str | None = Header(None), x_role: str | None = Header(None)):
    actor, role = auth(x_actor,x_role,'mobile:sync')
    accepted=[]
    with connect() as c:
        for item in data.items:
            qid=str(uuid.uuid4()); payload={'client_ref':item.client_ref,'event_type':item.event_type,'data':item.data}
            c.execute('INSERT INTO mobile_sync_queue(id,device_id,officer,payload_json,status) VALUES(?,?,?,?,?)',(qid,data.device_id,actor,json.dumps(payload,ensure_ascii=False),'synced'))
            accepted.append({'queue_id':qid,'client_ref':item.client_ref,'status':'accepted'})
    record_event(actor,role,'batch_sync','mobile_sync',data.device_id,{'accepted':len(accepted),'items':[i.model_dump() for i in data.items]})
    return {'device_id':data.device_id,'accepted_count':len(accepted),'items':accepted,'note':'Server-side sync receipt; offline capture UI is a separate client app.'}

@router.get('/mobile/sync-queue')
def sync_queue(x_actor: str | None = Header(None), x_role: str | None = Header(None)):
    actor, role = auth(x_actor,x_role,'mobile:sync')
    return rows('SELECT id,device_id,officer,status,created_at,synced_at FROM mobile_sync_queue ORDER BY created_at DESC LIMIT 500')

# 4. Government Integration Gateway: connector registry only; no unapproved external API calls.
@router.post('/integrations/connectors')
def register_connector(data: ConnectorIn, x_actor: str | None = Header(None), x_role: str | None = Header(None)):
    actor, role = auth(x_actor,x_role,'integration:manage')
    cid=str(uuid.uuid4())
    with connect() as c:
        try: c.execute('INSERT INTO integration_connectors(id,name,system_code,base_url,auth_mode,notes) VALUES(?,?,?,?,?,?)',(cid,data.name,data.system_code,data.base_url,data.auth_mode,data.notes))
        except Exception as e:
            if 'UNIQUE' in str(e): raise HTTPException(409,'system_code already registered')
            raise
    record_event(actor,role,'register','integration_connector',cid,data.model_dump())
    return {'id':cid,'status':'registered','connection_status':'not_configured','note':'Requires official approval, credentials, API contract and security review.'}

@router.get('/integrations/connectors')
def list_connectors(x_actor: str | None = Header(None), x_role: str | None = Header(None)):
    actor, role = auth(x_actor,x_role,'integration:manage')
    return rows('SELECT * FROM integration_connectors ORDER BY name')

# 5. Disaster & Encroachment monitoring
@router.post('/field-incidents')
def report_incident(data: IncidentIn, x_actor: str | None = Header(None), x_role: str | None = Header(None)):
    actor, role = auth(x_actor,x_role,'incident:manage')
    if data.severity not in {'low','medium','high','critical'}: raise HTTPException(422,'severity must be low, medium, high or critical')
    iid=str(uuid.uuid4())
    with connect() as c: c.execute('INSERT INTO field_incidents(id,incident_type,village,survey_no,description,severity,latitude,longitude,evidence_ref,reported_by) VALUES(?,?,?,?,?,?,?,?,?,?)',(iid,data.incident_type,data.village,data.survey_no,data.description,data.severity,data.latitude,data.longitude,data.evidence_ref,actor))
    record_event(actor,role,'report','field_incident',iid,data.model_dump())
    return {'id':iid,'status':'reported','priority':data.severity}

@router.get('/field-incidents')
def list_incidents(village: str | None = None, status: str | None = None, x_actor: str | None = Header(None), x_role: str | None = Header(None)):
    actor, role = auth(x_actor,x_role,'incident:manage')
    clauses=[]; params=[]
    if village: clauses.append('village=?'); params.append(village)
    if status: clauses.append('status=?'); params.append(status)
    sql='SELECT * FROM field_incidents'+((' WHERE '+' AND '.join(clauses)) if clauses else '')+' ORDER BY CASE severity WHEN \'critical\' THEN 0 WHEN \'high\' THEN 1 WHEN \'medium\' THEN 2 ELSE 3 END, created_at DESC'
    return rows(sql,tuple(params))
