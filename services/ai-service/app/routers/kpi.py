from fastapi import APIRouter, Depends

from ..db import query, query_one
from ..security import get_current_user

router = APIRouter(prefix="/kpi", tags=["kpi"])


@router.get("/overview")
def overview(user: dict = Depends(get_current_user)):
    """Headline KPIs for the city operations dashboard."""
    devices = query_one("SELECT count(*) AS c FROM devices")["c"]
    online = query_one(
        "SELECT count(*) AS c FROM devices WHERE last_seen > now() - INTERVAL '2 minutes'"
    )["c"]
    throughput = query_one(
        "SELECT count(*) AS c FROM telemetry WHERE time > now() - INTERVAL '1 minute'"
    )["c"]
    open_alerts = query_one("SELECT count(*) AS c FROM alerts WHERE status='open'")["c"]
    critical = query_one(
        "SELECT count(*) AS c FROM alerts WHERE status='open' AND level='critical'"
    )["c"]

    metrics = query(
        """SELECT sensor_type,
                  round(avg(value)::numeric, 2) AS avg_value,
                  count(*) AS devices
           FROM latest_telemetry WHERE value IS NOT NULL
           GROUP BY sensor_type ORDER BY sensor_type"""
    )
    return {
        "devices_total": devices,
        "devices_online": online,
        "msgs_per_min": throughput,
        "alerts_open": open_alerts,
        "alerts_critical": critical,
        "metrics": metrics,
    }


@router.get("/districts")
def districts(user: dict = Depends(get_current_user)):
    return query(
        """SELECT d.id, d.name, d.center_lat, d.center_lon, d.population,
                  count(dev.device_id) AS devices
           FROM districts d
           LEFT JOIN devices dev ON dev.district = d.id
           GROUP BY d.id, d.name, d.center_lat, d.center_lon, d.population
           ORDER BY d.id"""
    )
