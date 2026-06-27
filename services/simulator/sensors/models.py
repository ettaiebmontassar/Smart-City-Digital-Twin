"""Concrete virtual sensor models for the Smart City Digital Twin.

Every model produces realistic, time-coherent readings with diurnal cycles,
spatial bias (e.g. the Industrial district is dirtier), and plausible anomalies.
"""
from __future__ import annotations

import random

from .base import Sensor, clamp, diurnal, rush_hour_factor, is_daytime

# Districts that bias certain phenomena.
INDUSTRIAL = {"district3", "district5"}   # Industrial, Harbor — dirtier/louder
GREEN = {"district4", "district6"}        # Greenfield, University — cleaner


# ───────────────────────────── Air quality ──────────────────────────────
class AirQualitySensor(Sensor):
    sensor_type = "airquality"
    primary_metric = "aqi"

    def _measure(self, hour):
        traffic = rush_hour_factor(hour)
        base = 35 + 60 * traffic
        if self.district in INDUSTRIAL:
            base += 40
        if self.district in GREEN:
            base -= 15
        pm25 = clamp(base * 0.5 + self.rng.gauss(0, 6), 2, 500)
        pm10 = clamp(pm25 * 1.6 + self.rng.gauss(0, 8), 4, 600)
        no2 = clamp(20 + 50 * traffic + self.rng.gauss(0, 5), 2, 400)
        o3 = clamp(30 + 40 * (1 - traffic) + self.rng.gauss(0, 6), 2, 300)
        co = clamp(0.3 + 1.5 * traffic + self.rng.gauss(0, 0.1), 0.05, 15)
        # US-EPA-style AQI dominated by PM2.5 here.
        aqi = clamp(pm25 * 1.8 + self.rng.gauss(0, 4), 5, 500)
        return {"aqi": round(aqi, 1), "pm25": round(pm25, 1), "pm10": round(pm10, 1),
                "no2": round(no2, 1), "o3": round(o3, 1), "co": round(co, 2)}

    def _apply_anomaly(self, reading):
        spike = self.rng.uniform(2.5, 4.0)
        for k in ("aqi", "pm25", "pm10"):
            reading[k] = round(clamp(reading[k] * spike, 0, 600), 1)
        return reading


# ───────────────────────────── Weather ──────────────────────────────────
class WeatherStation(Sensor):
    sensor_type = "weather"
    primary_metric = "temperature"

    def _measure(self, hour):
        temp = diurnal(hour, peak_hour=15, amplitude=6, base=20) + self.rng.gauss(0, 0.6)
        humidity = clamp(70 - (temp - 20) * 2 + self.rng.gauss(0, 4), 10, 100)
        pressure = 1013 + self.rng.gauss(0, 3)
        wind = clamp(abs(self.rng.gauss(12, 6)), 0, 90)
        rainfall = max(0.0, self.rng.gauss(-0.5, 1.2)) if self.rng.random() < 0.15 else 0.0
        return {"temperature": round(temp, 1), "humidity": round(humidity, 1),
                "pressure": round(pressure, 1), "wind_speed": round(wind, 1),
                "wind_dir": round(self.rng.uniform(0, 360), 0),
                "rainfall": round(rainfall, 2)}


# ───────────────────────────── Parking ──────────────────────────────────
# Baseline occupancy per district — urban parking is chronically scarce; busy
# commercial/residential districts run near-full day and night.
PARKING_BASE = {
    "district1": 0.90,  # Downtown
    "district5": 0.88,  # Harbor
    "district3": 0.86,  # Industrial
    "district2": 0.80,  # Riverside
    "district4": 0.78,  # Greenfield
    "district6": 0.80,  # University
}


class ParkingSensor(Sensor):
    """A single-bay occupancy sensor. value = 1 (occupied) / 0 (free).

    Occupancy follows a Markov chain converging to a per-district target that
    rises with demand, so district-wide occupancy realistically crosses the
    "area full" threshold in busy districts (feeds the Node-RED aggregate rule).
    """
    sensor_type = "parking"
    primary_metric = "occupied"

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        base = PARKING_BASE.get(self.district, 0.80)
        self.occupied = self.rng.random() < base
        self.since_min = 0.0

    def _measure(self, hour):
        base = PARKING_BASE.get(self.district, 0.80)
        target = clamp(base + 0.06 * rush_hour_factor(hour), 0.1, 0.98)
        k = 0.25  # transition rate; steady-state occupancy == target
        if self.occupied:
            self.since_min += 1
            if self.rng.random() < k * (1 - target):
                self.occupied = False
                self.since_min = 0.0
        else:
            if self.rng.random() < k * target:
                self.occupied = True
                self.since_min = 0.0
        return {"occupied": 1 if self.occupied else 0,
                "duration_min": round(self.since_min, 0)}

    def _apply_anomaly(self, reading):
        # Stuck sensor: claims occupied for an implausibly long time.
        reading["duration_min"] = round(self.rng.uniform(1440, 5000), 0)
        return reading


# ─────────────────────────── Street lighting ────────────────────────────
class StreetLight(Sensor):
    sensor_type = "lighting"
    primary_metric = "power_w"

    def _measure(self, hour):
        on = not is_daytime(hour)
        # Adaptive dimming: brighter at peak pedestrian hours.
        brightness = 0 if not on else int(clamp(60 + 40 * rush_hour_factor(hour), 30, 100))

        # Operator overrides take priority over the day/night schedule.
        if self.cmd_overrides.get("force_off"):
            on, brightness = False, 0
        elif self.cmd_overrides.get("brightness") is not None:
            brightness = int(self.cmd_overrides["brightness"])
            on = brightness > 0

        power = 0.0 if not on else round(brightness / 100 * 150 + self.rng.gauss(0, 3), 1)
        return {"power_w": max(0.0, power), "brightness_pct": brightness,
                "on": 1 if on else 0, "voltage": round(230 + self.rng.gauss(0, 2), 1)}

    def _handle_command(self, command, params):
        if command == "turn_off":
            self.cmd_overrides = {"force_off": True}
            return "lamp off"
        if command == "turn_on":
            self.cmd_overrides = {}
            return "lamp on (auto)"
        if command == "set_brightness":
            self.cmd_overrides = {"brightness": int(params.get("value", 100))}
            return f"brightness {self.cmd_overrides['brightness']}%"
        return "ignored"

    def _apply_anomaly(self, reading):
        # Lamp drawing power while supposedly off, or a burnt-out lamp.
        if self.rng.random() < 0.5:
            reading.update({"on": 0, "brightness_pct": 0, "power_w": round(self.rng.uniform(40, 90), 1)})
        else:
            reading.update({"on": 1, "brightness_pct": 100, "power_w": 0.0})
        return reading


# ─────────────────────────── Traffic monitoring ─────────────────────────
class TrafficSensor(Sensor):
    sensor_type = "traffic"
    primary_metric = "congestion"

    def _measure(self, hour):
        load = rush_hour_factor(hour)
        if self.district == "district1":      # Downtown busier
            load = clamp(load * 1.25, 0, 1)
        vehicles = int(clamp(self.rng.gauss(200 * load, 25), 0, 600))
        free_flow = 60
        speed = clamp(free_flow * (1 - 0.8 * load) + self.rng.gauss(0, 4), 5, 90)
        congestion = round(clamp(100 * load + self.rng.gauss(0, 5), 0, 100), 1)
        return {"congestion": congestion, "vehicle_count": vehicles,
                "avg_speed": round(speed, 1),
                "occupancy_pct": round(clamp(load * 90 + self.rng.gauss(0, 5), 0, 100), 1)}

    def _apply_anomaly(self, reading):
        # Gridlock: speed collapses, congestion maxes out.
        reading.update({"congestion": 100.0, "avg_speed": round(self.rng.uniform(2, 8), 1),
                        "occupancy_pct": round(self.rng.uniform(95, 100), 1)})
        return reading


# ────────────────────────── Water consumption ───────────────────────────
class WaterMeter(Sensor):
    sensor_type = "water"
    primary_metric = "flow_rate"

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.total_liters = self.rng.uniform(10_000, 500_000)

    def _measure(self, hour):
        # Two domestic usage peaks (morning/evening).
        demand = max(rush_hour_factor(hour), 0.15)
        flow = clamp(self.rng.gauss(8 * demand, 1.5), 0, 60)   # L/min
        self.total_liters += flow * (5 / 60.0)
        return {"flow_rate": round(flow, 2), "total_liters": round(self.total_liters, 1),
                "pressure_bar": round(clamp(self.rng.gauss(3.0, 0.2), 1.0, 6.0), 2)}

    def _apply_anomaly(self, reading):
        # Suspected leak: sustained high flow at low pressure.
        reading["flow_rate"] = round(self.rng.uniform(35, 80), 2)
        reading["pressure_bar"] = round(self.rng.uniform(0.8, 1.6), 2)
        return reading


# ────────────────────────── Energy consumption ──────────────────────────
class EnergyMeter(Sensor):
    sensor_type = "energy"
    primary_metric = "power_kw"

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.total_kwh = self.rng.uniform(1000, 80_000)

    def _measure(self, hour):
        # Morning + evening residential peaks, industrial baseline higher.
        load = 0.4 + 0.6 * rush_hour_factor(hour)
        if self.district in INDUSTRIAL:
            load += 0.5
        power = clamp(self.rng.gauss(5 * load, 0.8), 0.1, 50)   # kW
        self.total_kwh += power * (5 / 60.0)
        voltage = 230 + self.rng.gauss(0, 3)
        current = power * 1000 / voltage
        return {"power_kw": round(power, 2), "total_kwh": round(self.total_kwh, 1),
                "voltage": round(voltage, 1), "current": round(current, 1),
                "power_factor": round(clamp(self.rng.gauss(0.92, 0.03), 0.6, 1.0), 2)}

    def _apply_anomaly(self, reading):
        # Load surge / theft pattern.
        reading["power_kw"] = round(self.rng.uniform(40, 90), 2)
        reading["power_factor"] = round(self.rng.uniform(0.4, 0.6), 2)
        return reading


# ────────────────────────── Noise pollution ─────────────────────────────
class NoiseSensor(Sensor):
    sensor_type = "noise"
    primary_metric = "noise_db"

    def _measure(self, hour):
        base = 45 + 25 * rush_hour_factor(hour) if is_daytime(hour) else 38
        if self.district in INDUSTRIAL:
            base += 8
        if self.district in GREEN:
            base -= 6
        db = clamp(base + self.rng.gauss(0, 3), 30, 130)
        return {"noise_db": round(db, 1),
                "peak_db": round(clamp(db + abs(self.rng.gauss(6, 3)), 30, 140), 1)}

    def _apply_anomaly(self, reading):
        reading["noise_db"] = round(self.rng.uniform(95, 125), 1)
        reading["peak_db"] = round(reading["noise_db"] + self.rng.uniform(3, 10), 1)
        return reading


# ────────────────────────── Waste management ────────────────────────────
class WasteSensor(Sensor):
    sensor_type = "waste"
    primary_metric = "fill_level"

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.fill = self.rng.uniform(0, 60)

    def _measure(self, hour):
        # Bins fill during the day; emptied when nearly full (collection).
        self.fill += clamp(self.rng.gauss(0.6, 0.3), 0, 5)
        if self.fill >= 100 or (self.fill > 80 and self.rng.random() < 0.02):
            self.fill = self.rng.uniform(0, 8)            # collection happened
        return {"fill_level": round(clamp(self.fill, 0, 100), 1),
                "temperature": round(self.rng.gauss(22, 4), 1),
                "battery_pct": round(clamp(self.rng.gauss(85, 8), 5, 100), 0)}

    def _apply_anomaly(self, reading):
        # Overflow + possible fire (high temperature).
        self.fill = 100.0
        reading.update({"fill_level": 100.0, "temperature": round(self.rng.uniform(50, 80), 1)})
        return reading


SENSOR_CLASSES = {
    "airquality": AirQualitySensor,
    "weather": WeatherStation,
    "parking": ParkingSensor,
    "lighting": StreetLight,
    "traffic": TrafficSensor,
    "water": WaterMeter,
    "energy": EnergyMeter,
    "noise": NoiseSensor,
    "waste": WasteSensor,
}


def make_sensor(sensor_type: str, device_id: str, district: str,
                lat: float, lon: float, rng: random.Random) -> Sensor:
    return SENSOR_CLASSES[sensor_type](device_id, district, lat, lon, rng)
