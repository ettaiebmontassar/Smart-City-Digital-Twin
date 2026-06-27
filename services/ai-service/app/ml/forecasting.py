"""Time-series forecasting for traffic, pollution and energy demand.

A GradientBoosting regressor is trained per (sensor_type, district) on cyclical
time features extracted from the hourly continuous aggregate. Models are cached
with a TTL so the API stays responsive. When history is too thin to learn from,
we fall back to a seasonal-naive estimate built from the diurnal average.
"""
from __future__ import annotations

import math
import time
from datetime import datetime, timedelta, timezone

import numpy as np
from sklearn.ensemble import GradientBoostingRegressor

from ..db import query

_CACHE: dict[tuple, tuple[float, object]] = {}
_TTL = 600  # seconds

UNITS = {"traffic": "congestion %", "airquality": "AQI", "energy": "kW"}


def _features(ts: datetime) -> list[float]:
    hour = ts.hour + ts.minute / 60.0
    return [
        math.sin(2 * math.pi * hour / 24),
        math.cos(2 * math.pi * hour / 24),
        math.sin(2 * math.pi * ts.weekday() / 7),
        math.cos(2 * math.pi * ts.weekday() / 7),
        1.0 if ts.weekday() >= 5 else 0.0,
    ]


def _load_history(sensor_type: str, district: str | None):
    sql = """
        SELECT bucket, avg_value
        FROM telemetry_hourly
        WHERE sensor_type = %s
          AND bucket > now() - INTERVAL '14 days'
          AND avg_value IS NOT NULL
    """
    params: list = [sensor_type]
    if district:
        sql += " AND district = %s"
        params.append(district)
    sql += " ORDER BY bucket"
    return query(sql, tuple(params))


class _SeasonalNaive:
    """Fallback: average value per hour-of-day."""

    def __init__(self, hourly_means: dict[int, float], overall: float):
        self.hourly = hourly_means
        self.overall = overall

    def predict_at(self, ts: datetime) -> float:
        return self.hourly.get(ts.hour, self.overall)


def _train(sensor_type: str, district: str | None):
    rows = _load_history(sensor_type, district)
    if len(rows) < 24:
        # Not enough history yet — seasonal-naive over whatever we have.
        by_hour: dict[int, list[float]] = {}
        for r in rows:
            by_hour.setdefault(r["bucket"].hour, []).append(float(r["avg_value"]))
        means = {h: float(np.mean(v)) for h, v in by_hour.items()}
        overall = float(np.mean([r["avg_value"] for r in rows])) if rows else 0.0
        return _SeasonalNaive(means, overall), "seasonal_naive"

    X = np.array([_features(r["bucket"]) for r in rows])
    y = np.array([float(r["avg_value"]) for r in rows])
    model = GradientBoostingRegressor(n_estimators=120, max_depth=3, learning_rate=0.08)
    model.fit(X, y)
    return model, "gradient_boosting"


def _get_model(sensor_type: str, district: str | None):
    key = (sensor_type, district)
    now = time.time()
    cached = _CACHE.get(key)
    if cached and now - cached[0] < _TTL:
        return cached[1]
    model = _train(sensor_type, district)
    _CACHE[key] = (now, model)
    return model


def forecast(sensor_type: str, district: str | None, horizon_hours: int = 24) -> dict:
    model, name = _get_model(sensor_type, district)
    start = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    points = []
    for h in range(1, horizon_hours + 1):
        ts = start + timedelta(hours=h)
        if isinstance(model, _SeasonalNaive):
            val = model.predict_at(ts)
        else:
            val = float(model.predict([_features(ts)])[0])
        points.append({"ts": ts.isoformat(), "value": round(max(val, 0.0), 2)})

    return {
        "target": sensor_type,
        "district": district,
        "unit": UNITS.get(sensor_type, "value"),
        "horizon_hours": horizon_hours,
        "points": points,
        "model": name,
    }
