"""Base sensor model + helpers shared by every virtual device.

Each Sensor holds its own state across ticks so it can produce *temporally
coherent* readings (cumulative meters, slowly filling bins, diurnal cycles)
rather than independent random noise.
"""
from __future__ import annotations

import math
import random
from datetime import datetime, timezone


def clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def diurnal(hour: float, peak_hour: float = 14.0, amplitude: float = 1.0,
            base: float = 0.0) -> float:
    """A smooth 24h sinusoid peaking at ``peak_hour`` (0..23)."""
    phase = (hour - peak_hour) / 24.0 * 2 * math.pi
    return base + amplitude * math.cos(phase)


def rush_hour_factor(hour: float) -> float:
    """Two commute peaks (~08:00 and ~18:00), low overnight. Range ~0.1..1.0."""
    morning = math.exp(-((hour - 8) ** 2) / 4.0)
    evening = math.exp(-((hour - 18) ** 2) / 5.0)
    return clamp(0.12 + 0.9 * max(morning, evening), 0.0, 1.0)


def is_daytime(hour: float) -> bool:
    return 6.5 <= hour <= 19.5


class Sensor:
    """Abstract virtual sensor."""

    sensor_type: str = "generic"
    #: name of the primary scalar metric stored in telemetry.value
    primary_metric: str = "value"

    def __init__(self, device_id: str, district: str, lat: float, lon: float,
                 rng: random.Random):
        self.device_id = device_id
        self.district = district
        self.lat = lat
        self.lon = lon
        self.rng = rng
        self.status = "active"      # active / faulty
        self.faulty_ticks = 0
        #: operator command state (downlink). Persists until changed/restarted.
        self.cmd_overrides: dict = {}
        #: per-device publish interval override (seconds); None = use global.
        self.interval_override = None
        #: last command applied, echoed back in telemetry for confirmation.
        self.last_command = None

    # -- commands (downlink) ----------------------------------------------
    def apply_command(self, command: str, params: dict | None) -> str:
        """Handle an operator command received on city/.../{id}/cmd."""
        params = params or {}
        if command in ("restart", "reset"):
            self.status = "active"
            self.faulty_ticks = 0
            self.cmd_overrides = {}
            self.interval_override = None
            result = "restarted"
        elif command == "set_interval":
            sec = float(params.get("seconds", 0) or 0)
            self.interval_override = sec if sec > 0 else None
            result = f"interval={self.interval_override or 'default'}"
        elif command == "simulate_fault":
            self.status = "faulty"
            self.faulty_ticks = int(params.get("ticks", 20))
            result = "fault injected"
        else:
            result = self._handle_command(command, params)
        self.last_command = {"command": command, "result": result}
        return result

    def _handle_command(self, command: str, params: dict) -> str:
        """Sensor-specific commands. Override in subclasses."""
        return "ignored"

    # -- lifecycle ---------------------------------------------------------
    def maybe_fail(self, failure_rate: float) -> None:
        """Randomly enter/recover from a fault state."""
        if self.status == "faulty":
            self.faulty_ticks -= 1
            if self.faulty_ticks <= 0:
                self.status = "active"
        elif self.rng.random() < failure_rate:
            self.status = "faulty"
            self.faulty_ticks = self.rng.randint(3, 40)

    # -- reading -----------------------------------------------------------
    def _measure(self, hour: float) -> dict:
        """Return the raw metric dict for the current hour. Override me."""
        raise NotImplementedError

    def _apply_anomaly(self, reading: dict) -> dict:
        """Override to inject a sensor-specific anomaly. Default: scale primary."""
        reading[self.primary_metric] = round(reading[self.primary_metric] * 2.0, 3)
        return reading

    def sample(self, anomaly_rate: float) -> dict:
        now = datetime.now(timezone.utc)
        hour = now.hour + now.minute / 60.0

        reading_status = "ok"
        if self.status == "faulty":
            # A faulty device reports a flat-line / null-ish frame.
            reading = self._measure(hour)
            reading = {k: None for k in reading}
            reading_status = "fault"
        else:
            reading = self._measure(hour)
            if self.rng.random() < anomaly_rate:
                reading = self._apply_anomaly(reading)
                reading_status = "anomaly"

        primary = reading.get(self.primary_metric)
        # Echo the last operator command back for the confirmation loop.
        if self.last_command is not None and reading_status != "fault":
            reading = {**reading, "last_command": self.last_command["command"]}
        return {
            "device_id": self.device_id,
            "district": self.district,
            "sensor_type": self.sensor_type,
            "ts": now.isoformat(),
            "lat": self.lat,
            "lon": self.lon,
            "status": reading_status,
            "value": primary,
            "metrics": reading,
        }
