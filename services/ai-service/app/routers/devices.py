from fastapi import APIRouter, Depends, HTTPException, Query, Request

from ..db import query, query_one
from ..mqtt_pub import publish_command
from ..schemas import DeviceCommand
from ..security import get_current_user, require_role, write_audit

router = APIRouter(prefix="/devices", tags=["devices"])


@router.get("")
def list_devices(
    sensor_type: str | None = None,
    district: str | None = None,
    status: str | None = None,
    limit: int = Query(500, le=5000),
    offset: int = 0,
    user: dict = Depends(get_current_user),
):
    clauses, params = [], []
    if sensor_type:
        clauses.append("sensor_type = %s"); params.append(sensor_type)
    if district:
        clauses.append("district = %s"); params.append(district)
    if status:
        clauses.append("status = %s"); params.append(status)
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    params += [limit, offset]
    return query(
        f"""SELECT device_id, sensor_type, district, lat, lon, status, firmware,
                   last_seen, registered_at
            FROM devices {where}
            ORDER BY device_id LIMIT %s OFFSET %s""",
        tuple(params),
    )


@router.get("/stats")
def device_stats(user: dict = Depends(get_current_user)):
    return {
        "by_type": query(
            "SELECT sensor_type, count(*) AS count FROM devices GROUP BY sensor_type ORDER BY 1"),
        "by_district": query(
            "SELECT district, count(*) AS count FROM devices GROUP BY district ORDER BY 1"),
        "by_status": query(
            "SELECT status, count(*) AS count FROM devices GROUP BY status"),
        "total": query_one("SELECT count(*) AS total FROM devices")["total"],
    }


@router.get("/{device_id}")
def get_device(device_id: str, user: dict = Depends(get_current_user)):
    dev = query_one("SELECT * FROM devices WHERE device_id = %s", (device_id,))
    if not dev:
        raise HTTPException(404, "Device not found")
    dev["latest"] = query_one(
        """SELECT time, value, payload, status FROM telemetry
           WHERE device_id = %s ORDER BY time DESC LIMIT 1""",
        (device_id,),
    )
    return dev


@router.post("/{device_id}/command")
def send_command(
    device_id: str,
    cmd: DeviceCommand,
    request: Request,
    user: dict = Depends(require_role("city_operator")),
):
    dev = query_one("SELECT device_id, district, sensor_type FROM devices WHERE device_id = %s",
                    (device_id,))
    if not dev:
        raise HTTPException(404, "Device not found")

    topic = f"city/{dev['district']}/{dev['sensor_type']}/{device_id}/cmd"
    try:
        sent = publish_command(topic, cmd.command, cmd.params)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(502, f"Failed to publish command to MQTT: {exc}")

    write_audit(user, "device_command", device_id, request,
                {"command": cmd.command, "params": cmd.params, "topic": topic})
    return {"status": "published", "topic": topic, "command": cmd.command,
            "params": cmd.params, "sent": sent}
