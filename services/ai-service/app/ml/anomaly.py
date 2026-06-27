"""Unsupervised anomaly detection over recent telemetry.

Fits an IsolationForest on the recent value distribution for a sensor type and
flags the most outlying readings. Useful for catching pollution spikes, energy
surges, water leaks, etc. independently of the static Node-RED thresholds.
"""
from __future__ import annotations

import numpy as np
from sklearn.ensemble import IsolationForest

from ..db import query


def detect(sensor_type: str, window_minutes: int = 30, contamination: float = 0.02,
           limit: int = 50) -> list[dict]:
    rows = query(
        """
        SELECT device_id, district, sensor_type, value, time
        FROM telemetry
        WHERE sensor_type = %s
          AND time > now() - (%s || ' minutes')::interval
          AND value IS NOT NULL
          AND status <> 'fault'
        """,
        (sensor_type, window_minutes),
    )
    if len(rows) < 30:
        return []

    X = np.array([[float(r["value"])] for r in rows])
    model = IsolationForest(contamination=contamination, random_state=42, n_estimators=100)
    model.fit(X)
    scores = model.decision_function(X)        # lower = more anomalous
    preds = model.predict(X)                   # -1 = anomaly

    out = []
    for r, score, pred in zip(rows, scores, preds):
        if pred == -1:
            out.append({
                "device_id": r["device_id"],
                "sensor_type": r["sensor_type"],
                "district": r["district"],
                "value": float(r["value"]),
                "score": round(float(score), 4),
                "is_anomaly": True,
                "ts": r["time"].isoformat(),
            })
    out.sort(key=lambda x: x["score"])
    return out[:limit]
