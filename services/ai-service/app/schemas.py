"""Pydantic request/response models."""
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    username: str


class UserOut(BaseModel):
    username: str
    email: Optional[str] = None
    role: str
    is_active: bool = True


class TelemetryIn(BaseModel):
    ts: str
    device_id: str
    district: str
    sensor_type: str
    value: Optional[float] = None
    status: str = "ok"
    metrics: dict[str, Any] = {}


class AlertIn(BaseModel):
    device_id: Optional[str] = None
    district: Optional[str] = None
    sensor_type: Optional[str] = None
    rule: str
    level: str           # low | medium | high | critical
    message: str
    value: Optional[float] = None
    threshold: Optional[float] = None


class AlertAction(BaseModel):
    note: Optional[str] = None


class DeviceCommand(BaseModel):
    command: str
    params: dict[str, Any] = {}


class ForecastPoint(BaseModel):
    ts: str
    value: float


class ForecastOut(BaseModel):
    target: str
    district: Optional[str] = None
    unit: str
    horizon_hours: int
    points: list[ForecastPoint]
    model: str


class AnomalyOut(BaseModel):
    device_id: str
    sensor_type: str
    district: str
    value: float
    score: float
    is_anomaly: bool
    ts: str
