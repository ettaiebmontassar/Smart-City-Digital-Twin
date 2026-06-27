"""Smart City Digital Twin — AI & API service (FastAPI).

Exposes authentication, device/telemetry/alert management, KPIs and the
machine-learning analytics (forecasting, anomaly detection, failure prediction).
"""
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .db import execute, init_pool, query_one
from .routers import admin, alerts, analytics, auth, devices, ingest, kpi, telemetry
from .security import hash_password

# Background refresh of device freshness, kept off the high-frequency ingest
# path (which is append-only) to avoid lock contention/deadlocks. One writer,
# one transaction every few seconds — no concurrency on the devices table.
_refresh_stop = threading.Event()


def _device_status_refresher():
    sql = """
        UPDATE devices d
           SET last_seen = s.t,
               status = CASE WHEN s.st = 'fault' THEN 'faulty' ELSE 'active' END
        FROM (
            SELECT DISTINCT ON (device_id) device_id, time AS t, status AS st
            FROM telemetry
            WHERE time > now() - INTERVAL '90 seconds'
            ORDER BY device_id, time DESC
        ) s
        WHERE d.device_id = s.device_id
    """
    while not _refresh_stop.is_set():
        try:
            execute(sql)
        except Exception as exc:  # noqa: BLE001
            print(f"[refresher] {exc}", flush=True)
        _refresh_stop.wait(15)

# Default accounts created on first boot (change passwords in production!).
DEFAULT_USERS = [
    ("admin",    "admin@smartcity.local",    "admin123",    "super_admin"),
    ("operator", "operator@smartcity.local", "operator123", "city_operator"),
    ("analyst",  "analyst@smartcity.local",  "analyst123",  "analyst"),
    ("viewer",   "viewer@smartcity.local",   "viewer123",   "viewer"),
]


def seed_users():
    for username, email, password, role in DEFAULT_USERS:
        exists = query_one("SELECT 1 FROM users WHERE username = %s", (username,))
        if not exists:
            execute(
                """INSERT INTO users (username, email, hashed_password, role)
                   VALUES (%s, %s, %s, %s)""",
                (username, email, hash_password(password), role),
            )
            print(f"[seed] created user '{username}' ({role})", flush=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_pool()
    seed_users()
    refresher = threading.Thread(target=_device_status_refresher, daemon=True)
    refresher.start()
    print("[ai-service] ready", flush=True)
    yield
    _refresh_stop.set()


app = FastAPI(
    title="Smart City Digital Twin API",
    description="AI analytics, device management, telemetry & alerting for the digital twin.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # tighten to the dashboard origin in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (auth.router, devices.router, telemetry.router, alerts.router,
          analytics.router, kpi.router, ingest.router, admin.router):
    app.include_router(r)


@app.get("/health", tags=["meta"])
def health():
    try:
        query_one("SELECT 1")
        return {"status": "ok", "db": "up"}
    except Exception as exc:  # noqa: BLE001
        return {"status": "degraded", "db": str(exc)}


@app.get("/", tags=["meta"])
def root():
    return {"service": "smart-city-ai", "docs": "/docs", "health": "/health"}
