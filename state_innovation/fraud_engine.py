"""Explainable, rules-based fraud prevention and detection for SecureLand.

This is a triage aid, not a legal finding or a trained/validated ML model.
"""
from __future__ import annotations
import hashlib, json, re, uuid
from datetime import datetime, timezone
from .db import connect, rows

MODEL_VERSION = "rules-1.0.0"
SUSPICIOUS_TERMS = ("forgery", "forged", "fraud", "fake", "duplicate", "tamper",
                    "बनावट", "फसवणूक", "दुबार", "छेडछाड", "खोटे")


def _normal(value: str | None) -> str:
    return re.sub(r"\s+", " ", (value or "").strip()).casefold()


def assess(payload: dict) -> dict:
    """Score known risk indicators and return human-readable reasons."""
    points = 0
    factors: list[dict] = []
    def add(code: str, points_value: int, detail: str):
        nonlocal points
        points += points_value
        factors.append({"code": code, "points": points_value, "detail": detail})

    village = (payload.get("village") or "").strip()
    survey_no = (payload.get("survey_no") or "").strip()
    land_id = payload.get("land_record_id")
    applicant = _normal(payload.get("applicant"))
    holder = _normal(payload.get("recorded_holder"))
    details = _normal(payload.get("details"))

    if village and survey_no:
        matches = rows("SELECT id FROM land_records WHERE lower(trim(village))=lower(trim(?)) AND lower(trim(survey_no))=lower(trim(?))", (village, survey_no))
        if len(matches) > 1 or (len(matches) == 1 and land_id and matches[0]["id"] != land_id):
            add("DUPLICATE_PARCEL_REFERENCE", 35, "एकाच गाव/सर्वे क्रमांकासाठी एकापेक्षा अधिक नोंदी आढळल्या; वैध उपविभाग आहे का ते तपासा.")

    if land_id:
        recent = rows("SELECT COUNT(*) AS n FROM mutation_applications WHERE land_record_id=? AND created_at >= datetime('now','-30 days')", (land_id,))
        if recent and recent[0]["n"] >= 3:
            add("UNUSUAL_MUTATION_FREQUENCY", 20, "या जमीन नोंदीवर मागील 30 दिवसांत 3 किंवा अधिक फेरफार अर्ज आहेत.")

    if applicant and holder and applicant != holder:
        add("APPLICANT_HOLDER_NAME_MISMATCH", 15, "अर्जदाराचे नाव नोंदधारकाच्या नावाशी जुळत नाही; प्रतिनिधित्व/वारस/हक्क कागदपत्रे तपासा.")

    if not payload.get("source_verified", False):
        add("SOURCE_NOT_VERIFIED", 10, "मूळ अधिकृत स्रोताशी दस्तऐवज पडताळलेला नाही.")

    if payload.get("original_record_match") is False:
        add("RECORD_CONTENT_MISMATCH", 30, "सादर माहिती आणि उपलब्ध मूळ नोंदीमध्ये विसंगती नोंदवली आहे.")

    if payload.get("document_sha256"):
        digest = payload["document_sha256"].strip().lower()
        if not re.fullmatch(r"[a-f0-9]{64}", digest):
            add("INVALID_DOCUMENT_HASH_FORMAT", 10, "दस्तऐवज SHA-256 hash स्वरूप वैध नाही.")
        else:
            prior = rows("SELECT assessment_id,land_record_id FROM fraud_document_fingerprints WHERE sha256=?", (digest,))
            if prior and all(p["land_record_id"] != land_id for p in prior):
                add("DOCUMENT_HASH_REUSED", 35, "तोच दस्तऐवज hash वेगळ्या जमीन नोंदीसाठी पूर्वी नोंदवलेला आहे.")

    found_terms = [term for term in SUSPICIOUS_TERMS if term in details]
    if found_terms:
        add("SUSPICIOUS_TEXT_INDICATORS", 20, "वर्णनात संशय दर्शवणारे शब्द आढळले: " + ", ".join(found_terms))

    points = min(points, 100)
    level = "critical" if points >= 75 else "high" if points >= 50 else "medium" if points >= 25 else "low"
    return {"score": points, "level": level, "factors": factors,
            "model_version": MODEL_VERSION,
            "decision": "HUMAN_REVIEW_REQUIRED" if points >= 25 else "ROUTINE_REVIEW",
            "disclaimer": "Rule-based screening only. A risk flag is not proof of fraud and must not automatically reject a citizen application."}


def save_assessment(payload: dict, actor: str, role: str) -> dict:
    result = assess(payload)
    assessment_id = str(uuid.uuid4())
    land_id = payload.get("land_record_id")
    with connect() as c:
        c.execute("INSERT INTO fraud_assessments(id,land_record_id,village,survey_no,applicant,score,level,factors_json,model_version,created_by) VALUES(?,?,?,?,?,?,?,?,?,?)",
                  (assessment_id, land_id, payload.get("village", ""), payload.get("survey_no", ""), payload.get("applicant", ""), result["score"], result["level"], json.dumps(result["factors"], ensure_ascii=False), MODEL_VERSION, actor))
        digest = payload.get("document_sha256")
        if digest and re.fullmatch(r"[a-fA-F0-9]{64}", digest):
            c.execute("INSERT INTO fraud_document_fingerprints(id,assessment_id,land_record_id,sha256) VALUES(?,?,?,?)",
                      (str(uuid.uuid4()), assessment_id, land_id, digest.lower()))
    return {"assessment_id": assessment_id, **result}
