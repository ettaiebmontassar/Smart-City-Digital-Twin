"""Administration endpoints — restricted to Super Admin.

Surfaces user management and the audit trail so the Super Admin dashboard is
visibly distinct from the operator/analyst/viewer views.
"""
from fastapi import APIRouter, Depends, Query

from ..db import query, query_one
from ..security import require_role

router = APIRouter(prefix="/admin", tags=["admin"])
_admin = require_role("super_admin")


@router.get("/users")
def list_users(user: dict = Depends(_admin)):
    return query(
        """SELECT id, username, email, role, is_active, created_at
           FROM users ORDER BY id"""
    )


@router.get("/audit")
def audit_log(
    action: str | None = None,
    limit: int = Query(150, le=1000),
    user: dict = Depends(_admin),
):
    clauses, params = [], []
    if action:
        clauses.append("action = %s"); params.append(action)
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    params.append(limit)
    return query(
        f"""SELECT time, username, role, action, resource, ip, details
            FROM audit_logs {where} ORDER BY time DESC LIMIT %s""",
        tuple(params),
    )


@router.get("/stats")
def admin_stats(user: dict = Depends(_admin)):
    return {
        "users_by_role": query("SELECT role, count(*) AS count FROM users GROUP BY role ORDER BY role"),
        "users_total": query_one("SELECT count(*) AS c FROM users")["c"],
        "audit_24h": query_one(
            "SELECT count(*) AS c FROM audit_logs WHERE time > now() - INTERVAL '24 hours'")["c"],
        "logins_24h": query_one(
            "SELECT count(*) AS c FROM audit_logs WHERE action='login_success' AND time > now() - INTERVAL '24 hours'")["c"],
        "commands_24h": query_one(
            "SELECT count(*) AS c FROM audit_logs WHERE action='device_command' AND time > now() - INTERVAL '24 hours'")["c"],
    }
