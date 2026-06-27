"""Internal ingestion endpoint used by Node-RED to persist validated telemetry.

Node-RED batches readings and POSTs them here; we bulk-insert into the
hypertable. This path is intentionally **append-only** (no UPDATE) so highly
concurrent batches never contend/deadlock on shared rows — device freshness
(``last_seen``/``status``) is refreshed out-of-band by a periodic background
task (see app.main). Unauthenticated by design for the internal Docker network.
"""
from __future__ import annotations

import json

from fastapi import APIRouter
from psycopg2.extras import execute_values

from ..db import get_conn
from ..schemas import TelemetryIn

router = APIRouter(prefix="/ingest", tags=["ingest"])


@router.post("/telemetry")
def ingest_telemetry(rows: list[TelemetryIn]):
    if not rows:
        return {"inserted": 0}

    tel_rows = [
        (r.ts, r.device_id, r.district, r.sensor_type, r.value,
         json.dumps(r.metrics or {}), r.status)
        for r in rows
    ]

    with get_conn() as conn:
        with conn.cursor() as cur:
            execute_values(
                cur,
                """INSERT INTO telemetry
                       (time, device_id, district, sensor_type, value, payload, status)
                   VALUES %s""",
                tel_rows,
                template="(%s,%s,%s,%s,%s,%s::jsonb,%s)",
                page_size=1000,
            )
    return {"inserted": len(tel_rows)}
