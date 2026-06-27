"""Predictive maintenance — estimate which devices are likely to fail.

Risk is derived from observable degradation signals over the last 24h:
  * fault frequency (share of frames reported as 'fault')
  * anomaly frequency
  * silence (time since last reading vs. expected cadence)
  * low battery (waste sensors)
A logistic squashing turns the weighted signal into a 0..1 probability.
"""
from __future__ import annotations

import math

from ..db import query


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


def predict(limit: int = 25) -> list[dict]:
    rows = query(
        """
        WITH recent AS (
            SELECT device_id,
                   count(*)                                              AS frames,
                   avg((status = 'fault')::int)::float                  AS fault_rate,
                   avg((status = 'anomaly')::int)::float                AS anomaly_rate,
                   max(time)                                            AS last_seen,
                   avg((payload->>'battery_pct')::float)               AS battery
            FROM telemetry
            WHERE time > now() - INTERVAL '24 hours'
            GROUP BY device_id
        )
        SELECT r.*, d.sensor_type, d.district,
               EXTRACT(EPOCH FROM (now() - r.last_seen)) AS silence_sec
        FROM recent r
        JOIN devices d USING (device_id)
        WHERE r.frames > 5
        """,
    )

    scored = []
    for r in rows:
        # psycopg2 returns numeric/EXTRACT values as Decimal — coerce to float.
        fault = float(r["fault_rate"] or 0.0)
        anomaly = float(r["anomaly_rate"] or 0.0)
        silence = float(r["silence_sec"] or 0) / 3600.0       # hours silent
        battery = float(r["battery"]) if r["battery"] is not None else None
        battery_pen = 0.0
        if battery is not None and battery < 20:
            battery_pen = (20 - battery) / 20.0

        # Weighted log-odds.
        z = (-2.5
             + 6.0 * fault
             + 2.0 * anomaly
             + 1.2 * min(silence, 5.0)
             + 2.5 * battery_pen)
        prob = _sigmoid(z)
        scored.append({
            "device_id": r["device_id"],
            "sensor_type": r["sensor_type"],
            "district": r["district"],
            "failure_probability": round(prob, 3),
            "fault_rate": round(fault, 3),
            "anomaly_rate": round(anomaly, 3),
            "battery_pct": round(battery, 1) if battery is not None else None,
            "hours_silent": round(silence, 2),
        })

    scored.sort(key=lambda x: x["failure_probability"], reverse=True)
    return scored[:limit]
