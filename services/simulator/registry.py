"""Register the virtual fleet in the device registry (TimescaleDB).

Idempotent: re-running upserts on device_id. Uses a single batched insert so
10k+ devices register in well under a second.
"""
from __future__ import annotations

import time

import psycopg2
from psycopg2.extras import execute_values

import config
from fleet import api_key_for


def register_fleet(fleet, retries: int = 30):
    rows = [
        (s.device_id, s.sensor_type, s.district, s.lat, s.lon,
         "active", "v1.0.0", api_key_for(s.device_id))
        for s in fleet
    ]

    last_err = None
    for attempt in range(retries):
        try:
            conn = psycopg2.connect(config.DATABASE_URL)
            conn.autocommit = True
            with conn.cursor() as cur:
                execute_values(
                    cur,
                    """
                    INSERT INTO devices
                        (device_id, sensor_type, district, lat, lon, status, firmware, api_key)
                    VALUES %s
                    ON CONFLICT (device_id) DO UPDATE
                        SET district = EXCLUDED.district,
                            lat = EXCLUDED.lat,
                            lon = EXCLUDED.lon,
                            status = 'active'
                    """,
                    rows,
                    page_size=1000,
                )
            conn.close()
            print(f"[registry] registered {len(rows)} devices", flush=True)
            return
        except psycopg2.OperationalError as exc:
            last_err = exc
            print(f"[registry] DB not ready (attempt {attempt+1}/{retries}): {exc}", flush=True)
            time.sleep(2)
    raise RuntimeError(f"Could not register fleet: {last_err}")
