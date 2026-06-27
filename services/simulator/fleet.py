"""Build the virtual device fleet: distribute N devices across districts and
sensor types, assign stable IDs and geo-coordinates jittered around each
district centre."""
from __future__ import annotations

import hashlib
import random

import config
from sensors import make_sensor


def _device_id(sensor_type: str, n: int) -> str:
    return f"{sensor_type}-{n:05d}"


def build_fleet(rng: random.Random):
    """Return a list of instantiated Sensor objects."""
    districts = list(config.DISTRICT_CENTERS.keys())[: config.DISTRICTS]
    fleet = []
    counters = {t: 0 for t in config.SENSOR_WEIGHTS}

    # How many devices of each type.
    total = config.TOTAL_DEVICES
    per_type = {t: max(1, int(total * w)) for t, w in config.SENSOR_WEIGHTS.items()}

    for sensor_type, count in per_type.items():
        for _ in range(count):
            counters[sensor_type] += 1
            n = counters[sensor_type]
            # Deterministic district assignment spreads devices evenly.
            district = districts[n % len(districts)]
            clat, clon = config.DISTRICT_CENTERS[district]
            # ~±2.5km jitter.
            lat = clat + rng.uniform(-0.022, 0.022)
            lon = clon + rng.uniform(-0.028, 0.028)
            dev_id = _device_id(sensor_type, n)
            fleet.append(make_sensor(sensor_type, dev_id, district, lat, lon, rng))

    rng.shuffle(fleet)
    return fleet


def api_key_for(device_id: str) -> str:
    return hashlib.sha256(f"{device_id}:smartcity".encode()).hexdigest()[:32]
