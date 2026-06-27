from fastapi import APIRouter, Depends, Query

from ..db import query
from ..security import get_current_user

router = APIRouter(prefix="/telemetry", tags=["telemetry"])


@router.get("/latest")
def latest(
    sensor_type: str | None = None,
    district: str | None = None,
    limit: int = Query(2000, le=12000),
    user: dict = Depends(get_current_user),
):
    """Latest reading per device — powers the live map & heatmaps."""
    clauses, params = [], []
    if sensor_type:
        clauses.append("sensor_type = %s"); params.append(sensor_type)
    if district:
        clauses.append("district = %s"); params.append(district)
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    params.append(limit)
    return query(
        f"""SELECT device_id, district, sensor_type, value, status, time, lat, lon
            FROM latest_telemetry {where} LIMIT %s""",
        tuple(params),
    )


@router.get("/series")
def series(
    sensor_type: str,
    district: str | None = None,
    device_id: str | None = None,
    hours: int = Query(24, le=720),
    bucket: str = Query("5m", pattern="^(5m|1h)$"),
    user: dict = Depends(get_current_user),
):
    """Aggregated trend line from the continuous aggregates (or raw for a device)."""
    if device_id:
        return query(
            """SELECT time, value FROM telemetry
               WHERE device_id = %s AND time > now() - (%s||' hours')::interval
               ORDER BY time""",
            (device_id, hours),
        )
    view = "telemetry_5m" if bucket == "5m" else "telemetry_hourly"
    clauses = ["sensor_type = %s", "bucket > now() - (%s||' hours')::interval"]
    params: list = [sensor_type, hours]
    if district:
        clauses.append("district = %s"); params.append(district)
        return query(
            f"""SELECT bucket AS time, avg_value AS value
                FROM {view} WHERE {' AND '.join(clauses)} ORDER BY bucket""",
            tuple(params),
        )
    # City-wide: average the district rollups into one series per bucket.
    return query(
        f"""SELECT bucket AS time, round(avg(avg_value)::numeric, 2) AS value
            FROM {view} WHERE {' AND '.join(clauses)}
            GROUP BY bucket ORDER BY bucket""",
        tuple(params),
    )


@router.get("/heatmap")
def heatmap(sensor_type: str, user: dict = Depends(get_current_user)):
    """Per-point intensity for map heat layers (latest value per device)."""
    return query(
        """SELECT device_id, district, lat, lon, value
           FROM latest_telemetry WHERE sensor_type = %s AND value IS NOT NULL""",
        (sensor_type,),
    )


@router.get("/district-summary")
def district_summary(sensor_type: str, user: dict = Depends(get_current_user)):
    return query(
        """SELECT district,
                  round(avg(value)::numeric, 2) AS avg_value,
                  round(max(value)::numeric, 2) AS max_value,
                  count(*) AS devices
           FROM latest_telemetry
           WHERE sensor_type = %s AND value IS NOT NULL
           GROUP BY district ORDER BY district""",
        (sensor_type,),
    )
