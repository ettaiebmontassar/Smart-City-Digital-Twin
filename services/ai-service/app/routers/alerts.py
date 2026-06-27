from fastapi import APIRouter, Depends, HTTPException, Query, Request

from ..db import execute, query, query_one
from ..notifications import dispatch_async
from ..schemas import AlertAction, AlertIn
from ..security import get_current_user, require_role, write_audit

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("")
def list_alerts(
    status: str | None = Query(None, pattern="^(open|acknowledged|resolved)$"),
    level: str | None = None,
    limit: int = Query(200, le=2000),
    user: dict = Depends(get_current_user),
):
    clauses, params = [], []
    if status:
        clauses.append("status = %s"); params.append(status)
    if level:
        clauses.append("level = %s"); params.append(level)
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    params.append(limit)
    return query(
        f"SELECT * FROM alerts {where} ORDER BY created_at DESC LIMIT %s", tuple(params))


@router.get("/summary")
def summary(user: dict = Depends(get_current_user)):
    return {
        "by_level": query(
            "SELECT level, count(*) FROM alerts WHERE status='open' GROUP BY level"),
        "by_status": query("SELECT status, count(*) FROM alerts GROUP BY status"),
        "open_total": query_one(
            "SELECT count(*) AS c FROM alerts WHERE status='open'")["c"],
    }


@router.post("", status_code=201)
def create_alert(alert: AlertIn, request: Request):
    """Ingestion endpoint used by Node-RED business rules (and operators).

    Intentionally unauthenticated for the internal Docker network so Node-RED
    can post without managing a JWT; restrict at the network layer in prod.
    """
    if alert.level not in ("low", "medium", "high", "critical"):
        raise HTTPException(422, "Invalid level")
    row = execute(
        """INSERT INTO alerts (device_id, district, sensor_type, rule, level, message,
                               value, threshold)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *""",
        (alert.device_id, alert.district, alert.sensor_type, alert.rule, alert.level,
         alert.message, alert.value, alert.threshold),
    )
    channels = dispatch_async(alert.level, alert.rule, alert.message)
    execute(
        """INSERT INTO events (device_id, district, sensor_type, event_type, details)
           VALUES (%s,%s,%s,'alert_raised',%s::jsonb)""",
        (alert.device_id, alert.district, alert.sensor_type,
         __import__("json").dumps({"rule": alert.rule, "level": alert.level,
                                   "channels": channels})),
    )
    return {"alert": row, "notified": channels}


@router.post("/{alert_id}/acknowledge")
def acknowledge(alert_id: int, action: AlertAction, request: Request,
                user: dict = Depends(require_role("city_operator"))):
    row = execute(
        """UPDATE alerts SET status='acknowledged', acknowledged_by=%s
           WHERE id=%s AND status='open' RETURNING *""",
        (user["username"], alert_id),
    )
    if not row:
        raise HTTPException(404, "Open alert not found")
    write_audit(user, "alert_acknowledge", f"alert:{alert_id}", request,
                {"note": action.note})
    return row


@router.post("/{alert_id}/resolve")
def resolve(alert_id: int, action: AlertAction, request: Request,
            user: dict = Depends(require_role("city_operator"))):
    row = execute(
        """UPDATE alerts SET status='resolved', resolved_at=now(),
                            acknowledged_by=COALESCE(acknowledged_by,%s)
           WHERE id=%s AND status<>'resolved' RETURNING *""",
        (user["username"], alert_id),
    )
    if not row:
        raise HTTPException(404, "Alert not found or already resolved")
    write_audit(user, "alert_resolve", f"alert:{alert_id}", request, {"note": action.note})
    return row
