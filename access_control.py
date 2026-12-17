"""Central role-based permissions for SecureLand demonstration prototype.

These checks are application-level safeguards. Production requires server-side
identity, per-user jurisdiction assignments, and authorization at every API/DB boundary.
"""
ROLE_PERMISSIONS = {
    "Citizen": {"view_own", "submit_mutation", "submit_grievance", "track_own", "upload_supporting_document"},
    "Talathi": {"view_village", "create_draft_record", "review_mutation", "forward_case", "manage_field_survey", "manage_evidence", "view_village_analytics"},
    "Circle Officer": {"view_circle", "review_mutation", "forward_case", "return_case", "view_circle_analytics"},
    "Naib Tahsildar": {"view_taluka", "review_mutation", "forward_case", "return_case", "manage_grievances"},
    "Tahsildar": {"view_taluka", "review_mutation", "decide_mutation", "forward_case", "return_case", "manage_grievances", "manage_evidence", "verify_ledger", "view_taluka_analytics"},
    "SDO": {"view_subdivision", "review_escalated_cases", "forward_case", "return_case", "view_subdivision_analytics"},
    "Additional Collector": {"view_district", "review_escalated_cases", "forward_case", "return_case", "view_district_analytics"},
    "Collector": {"view_district", "monitor_district", "review_escalated_cases", "forward_case", "return_case", "view_district_analytics", "view_reports"},
    "Auditor": {"view_audit", "view_reports", "view_evidence", "verify_ledger"},
    "Admin": {"*"},
}

def can(role: str, permission: str) -> bool:
    grants = ROLE_PERMISSIONS.get(role, set())
    return "*" in grants or permission in grants

def require(role: str, permission: str) -> None:
    if not can(role, permission):
        raise PermissionError(f"Role {role!r} is not permitted to perform {permission!r}")
