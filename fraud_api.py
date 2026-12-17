from __future__ import annotations
import json, uuid
from fastapi import APIRouter, Header, HTTPException, Query
from pydantic import BaseModel, Field
from .db import connect, rows
from .security import allowed, audit, append_ledger
from .fraud_engine import assess, save_assessment

router = APIRouter(prefix='/api/v1/fraud', tags=['Fraud Prevention & Detection'])

class FraudCheckIn(BaseModel):
    land_record_id: str | None = None
    village: str = Field(default='', max_length=120)
    survey_no: str = Field(default='', max_length=80)
    applicant: str = Field(default='', max_length=160)
    recorded_holder: str = Field(default='', max_length=160)
    mutation_type: str = Field(default='', max_length=80)
    details: str = Field(default='', max_length=4000)
    source_verified: bool = False
    original_record_match: bool | None = None
    document_sha256: str | None = Field(default=None, pattern=r'^[A-Fa-f0-9]{64}$')

class ReviewIn(BaseModel):
    review_status: str = Field(pattern=r'^(cleared|confirmed_suspicious|needs_more_info)$')
    notes: str = Field(min_length=3, max_length=2000)


def guard(role: str, permission: str):
    if not allowed(role, permission):
        raise HTTPException(403, 'Permission denied')


def actor_info(x_actor: str | None, x_role: str | None):
    return (x_actor or 'prototype-user', x_role or 'Citizen')


@router.post('/prevention-check')
def prevention_check(data: FraudCheckIn, x_actor: str | None = Header(None), x_role: str | None = Header(None)):
    """Pre-submission risk screening. Does not block or reject an application."""
    actor, role = actor_info(x_actor, x_role)
    guard(role, 'fraud:assess')
    result = assess(data.model_dump())
    audit(actor, role, 'prevention_check', 'fraud_screening', None, {'score': result['score'], 'level': result['level']})
    return {**result, 'saved': False, 'next_step': 'Officer review required for medium/high/critical flags.'}


@router.post('/assessments')
def create_assessment(data: FraudCheckIn, x_actor: str | None = Header(None), x_role: str | None = Header(None)):
    actor, role = actor_info(x_actor, x_role)
    guard(role, 'fraud:assess')
    result = save_assessment(data.model_dump(), actor, role)
    audit(actor, role, 'create_assessment', 'fraud_assessment', result['assessment_id'], {'score': result['score'], 'level': result['level']})
    append_ledger('FRAUD_ASSESSMENT_CREATED', result['assessment_id'], {'score': result['score'], 'level': result['level'], 'model_version': result['model_version']})
    return result


@router.get('/assessments')
def list_assessments(level: str | None = None, review_status: str | None = None,
                     limit: int = Query(100, ge=1, le=500),
                     x_actor: str | None = Header(None), x_role: str | None = Header(None)):
    actor, role = actor_info(x_actor, x_role)
    guard(role, 'fraud:read')
    clauses, params = [], []
    if level:
        if level not in {'low','medium','high','critical'}: raise HTTPException(422, 'Invalid level')
        clauses.append('level=?'); params.append(level)
    if review_status:
        if review_status not in {'pending','cleared','confirmed_suspicious','needs_more_info'}: raise HTTPException(422, 'Invalid review_status')
        clauses.append('review_status=?'); params.append(review_status)
    sql = 'SELECT * FROM fraud_assessments' + ((' WHERE ' + ' AND '.join(clauses)) if clauses else '') + ' ORDER BY score DESC, created_at DESC LIMIT ?'
    params.append(limit)
    result = rows(sql, tuple(params))
    for item in result:
        item['factors'] = json.loads(item.pop('factors_json'))
    return {'count': len(result), 'assessments': result, 'note': 'Risk indicators are not proof of fraud.'}


@router.get('/dashboard')
def fraud_dashboard(x_actor: str | None = Header(None), x_role: str | None = Header(None)):
    actor, role = actor_info(x_actor, x_role)
    guard(role, 'fraud:read')
    summary = rows("SELECT level,review_status,COUNT(*) AS count FROM fraud_assessments GROUP BY level,review_status")
    return {'summary': summary,
            'total_assessments': rows('SELECT COUNT(*) AS n FROM fraud_assessments')[0]['n'],
            'pending_review': rows("SELECT COUNT(*) AS n FROM fraud_assessments WHERE review_status='pending'")[0]['n'],
            'policy': 'Human review only; no automatic denial or title determination.'}


@router.post('/assessments/{assessment_id}/review')
def review_assessment(assessment_id: str, data: ReviewIn,
                     x_actor: str | None = Header(None), x_role: str | None = Header(None)):
    actor, role = actor_info(x_actor, x_role)
    guard(role, 'fraud:review')
    existing = rows('SELECT id,score,level FROM fraud_assessments WHERE id=?', (assessment_id,))
    if not existing: raise HTTPException(404, 'Assessment not found')
    with connect() as c:
        c.execute("UPDATE fraud_assessments SET review_status=?,reviewed_by=?,review_notes=?,reviewed_at=CURRENT_TIMESTAMP WHERE id=?",
                  (data.review_status, actor, data.notes, assessment_id))
    audit(actor, role, 'review_assessment', 'fraud_assessment', assessment_id,
          {'review_status': data.review_status, 'notes': data.notes})
    append_ledger('FRAUD_ASSESSMENT_REVIEWED', assessment_id,
                  {'review_status': data.review_status, 'reviewed_by': actor})
    return {'assessment_id': assessment_id, 'review_status': data.review_status,
            'reviewed_by': actor, 'risk_score': existing[0]['score'],
            'note': 'This review status records an officer assessment; it is not a court finding.'}
