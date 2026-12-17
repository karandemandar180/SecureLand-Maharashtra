from __future__ import annotations
import hashlib, json, uuid
from .db import connect

ROLE_PERMISSIONS={
 'Citizen': {'citizen:create','citizen:read_own','notice:read_own','notice:object'},
 'Talathi': {'fraud:assess','fraud:read','land:read','land:create','mutation:read','mutation:update','forensics:intake','geo:observe','dashboard:village','notice:manage','dispute:manage','mobile:sync','incident:manage'},
 'Tahsildar': {'fraud:assess','fraud:read','fraud:review','land:read','mutation:read','mutation:decide','grievance:manage','forensics:intake','forensics:verify','ledger:verify','dashboard:taluka','notice:manage','dispute:manage','mobile:sync','incident:manage','integration:manage'},
 'DistrictAdmin': {'fraud:assess','fraud:read','fraud:review','land:read','mutation:read','grievance:manage','forensics:verify','ledger:verify','dashboard:district','notice:manage','dispute:manage','mobile:sync','incident:manage','integration:manage'},
 'StateAdmin': {'*'}, 'ForensicOfficer': {'fraud:assess','fraud:read','forensics:intake','forensics:verify','land:read','ledger:verify'}, 'Auditor': {'fraud:read','fraud:review','land:read','forensics:verify','ledger:verify','dashboard:state','notice:manage','dispute:manage','incident:manage'}
}
def allowed(role, permission):
    p=ROLE_PERMISSIONS.get(role,set()); return '*' in p or permission in p

def audit(actor, role, action, entity_type, entity_id=None, details=None):
    with connect() as c:
        c.execute('INSERT INTO audit_events(id,actor,role,action,entity_type,entity_id,details_json) VALUES(?,?,?,?,?,?,?)',
          (str(uuid.uuid4()),actor,role,action,entity_type,entity_id,json.dumps(details or {},ensure_ascii=False)))

def append_ledger(event_type, entity_id, payload):
    payload_hash=hashlib.sha256(json.dumps(payload,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    with connect() as c:
        last=c.execute('SELECT event_hash FROM ledger_events ORDER BY seq DESC LIMIT 1').fetchone()
        prev=last['event_hash'] if last else 'GENESIS'
        event_id=str(uuid.uuid4())
        body=f'{event_id}|{event_type}|{entity_id or ""}|{payload_hash}|{prev}'
        digest=hashlib.sha256(body.encode()).hexdigest()
        c.execute('INSERT INTO ledger_events(event_id,event_type,entity_id,payload_hash,previous_hash,event_hash) VALUES(?,?,?,?,?,?)',
          (event_id,event_type,entity_id,payload_hash,prev,digest))
        return {'event_id':event_id,'event_hash':digest,'previous_hash':prev}

def verify_ledger():
    events=[]
    with connect() as c: events=c.execute('SELECT * FROM ledger_events ORDER BY seq').fetchall()
    prev='GENESIS'
    for e in events:
        body=f"{e['event_id']}|{e['event_type']}|{e['entity_id'] or ''}|{e['payload_hash']}|{prev}"
        if e['previous_hash'] != prev or hashlib.sha256(body.encode()).hexdigest()!=e['event_hash']:
            return False, len(events), f"Integrity failure at sequence {e['seq']}"
        prev=e['event_hash']
    return True,len(events),'Ledger chain verified'
