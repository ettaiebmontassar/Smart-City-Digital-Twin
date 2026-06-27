-- ════════════════════════════════════════════════════════════════════
-- Smart City Digital Twin — database schema (TimescaleDB / PostgreSQL)
-- Runs once on first container start via docker-entrypoint-initdb.d.
-- ════════════════════════════════════════════════════════════════════
CREATE EXTENSION IF NOT EXISTS timescaledb;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ─────────────────────────── Reference data ──────────────────────────
CREATE TABLE districts (
    id          TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    center_lat  DOUBLE PRECISION NOT NULL,
    center_lon  DOUBLE PRECISION NOT NULL,
    population  INTEGER DEFAULT 0
);

-- A compact, realistic city laid out around a central point.
INSERT INTO districts (id, name, center_lat, center_lon, population) VALUES
    ('district1', 'Downtown',      36.8065, 10.1815, 145000),
    ('district2', 'Riverside',     36.8210, 10.1650, 98000),
    ('district3', 'Industrial',    36.7920, 10.2000, 64000),
    ('district4', 'Greenfield',    36.8300, 10.1900,112000),
    ('district5', 'Harbor',        36.7850, 10.1700, 87000),
    ('district6', 'University',    36.8150, 10.2100,103000);

-- ─────────────────────────── Device registry ─────────────────────────
CREATE TABLE devices (
    device_id     TEXT PRIMARY KEY,
    sensor_type   TEXT NOT NULL,
    district      TEXT NOT NULL REFERENCES districts(id),
    lat           DOUBLE PRECISION,
    lon           DOUBLE PRECISION,
    status        TEXT NOT NULL DEFAULT 'active',   -- active / faulty / offline
    firmware      TEXT DEFAULT 'v1.0.0',
    api_key       TEXT,
    registered_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_seen     TIMESTAMPTZ,
    metadata      JSONB NOT NULL DEFAULT '{}'::jsonb
);
CREATE INDEX idx_devices_type    ON devices (sensor_type);
CREATE INDEX idx_devices_district ON devices (district);

-- ─────────────────────────── Telemetry (hypertable) ──────────────────
CREATE TABLE telemetry (
    time        TIMESTAMPTZ NOT NULL,
    device_id   TEXT NOT NULL,
    district    TEXT NOT NULL,
    sensor_type TEXT NOT NULL,
    value       DOUBLE PRECISION,                  -- primary scalar metric
    payload     JSONB NOT NULL,                    -- full sensor reading
    status      TEXT NOT NULL DEFAULT 'ok'         -- ok / anomaly / fault
);
SELECT create_hypertable('telemetry', 'time', chunk_time_interval => INTERVAL '1 day');
CREATE INDEX idx_tel_device ON telemetry (device_id, time DESC);
CREATE INDEX idx_tel_type   ON telemetry (sensor_type, district, time DESC);
CREATE INDEX idx_tel_payload ON telemetry USING gin (payload);

-- ─────────────────────────── Event log (hypertable) ──────────────────
CREATE TABLE events (
    time        TIMESTAMPTZ NOT NULL DEFAULT now(),
    device_id   TEXT,
    district    TEXT,
    sensor_type TEXT,
    event_type  TEXT NOT NULL,
    details     JSONB NOT NULL DEFAULT '{}'::jsonb
);
SELECT create_hypertable('events', 'time', chunk_time_interval => INTERVAL '7 days');
CREATE INDEX idx_events_type ON events (event_type, time DESC);

-- ─────────────────────────── Alerts history ──────────────────────────
CREATE TABLE alerts (
    id              BIGSERIAL PRIMARY KEY,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    device_id       TEXT,
    district        TEXT,
    sensor_type     TEXT,
    rule            TEXT NOT NULL,
    level           TEXT NOT NULL CHECK (level IN ('low','medium','high','critical')),
    message         TEXT NOT NULL,
    value           DOUBLE PRECISION,
    threshold       DOUBLE PRECISION,
    status          TEXT NOT NULL DEFAULT 'open',   -- open / acknowledged / resolved
    acknowledged_by TEXT,
    resolved_at     TIMESTAMPTZ
);
CREATE INDEX idx_alerts_status ON alerts (status, created_at DESC);
CREATE INDEX idx_alerts_level  ON alerts (level, created_at DESC);

-- ─────────────────────────── Users & RBAC ────────────────────────────
CREATE TABLE users (
    id              BIGSERIAL PRIMARY KEY,
    username        TEXT UNIQUE NOT NULL,
    email           TEXT,
    hashed_password TEXT NOT NULL,
    role            TEXT NOT NULL CHECK (role IN ('super_admin','city_operator','analyst','viewer')),
    is_active       BOOLEAN NOT NULL DEFAULT true,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
-- Default users are seeded by the AI service on startup (bcrypt hashing in Python).

CREATE TABLE audit_logs (
    id        BIGSERIAL PRIMARY KEY,
    time      TIMESTAMPTZ NOT NULL DEFAULT now(),
    username  TEXT,
    role      TEXT,
    action    TEXT NOT NULL,
    resource  TEXT,
    ip        TEXT,
    details   JSONB NOT NULL DEFAULT '{}'::jsonb
);
CREATE INDEX idx_audit_time ON audit_logs (time DESC);

-- ─────────────────────── Continuous aggregates ───────────────────────
-- Hourly rollups powering historical analytics & Grafana without scanning raw rows.
CREATE MATERIALIZED VIEW telemetry_hourly
WITH (timescaledb.continuous) AS
SELECT time_bucket('1 hour', time) AS bucket,
       district,
       sensor_type,
       avg(value)   AS avg_value,
       max(value)   AS max_value,
       min(value)   AS min_value,
       count(*)     AS samples
FROM telemetry
GROUP BY bucket, district, sensor_type
WITH NO DATA;

SELECT add_continuous_aggregate_policy('telemetry_hourly',
    start_offset      => INTERVAL '3 hours',
    end_offset        => INTERVAL '1 hour',
    schedule_interval => INTERVAL '15 minutes');

-- 5-minute rollup for near-real-time dashboard trend lines.
CREATE MATERIALIZED VIEW telemetry_5m
WITH (timescaledb.continuous) AS
SELECT time_bucket('5 minutes', time) AS bucket,
       district,
       sensor_type,
       avg(value) AS avg_value,
       count(*)   AS samples
FROM telemetry
GROUP BY bucket, district, sensor_type
WITH NO DATA;

SELECT add_continuous_aggregate_policy('telemetry_5m',
    start_offset      => INTERVAL '30 minutes',
    end_offset        => INTERVAL '5 minutes',
    schedule_interval => INTERVAL '1 minute');

-- ─────────────────────────── Retention / compression ─────────────────
-- Keep raw telemetry 30 days; compress chunks older than 2 days.
ALTER TABLE telemetry SET (
    timescaledb.compress,
    timescaledb.compress_segmentby = 'sensor_type, district'
);
SELECT add_compression_policy('telemetry', INTERVAL '2 days');
SELECT add_retention_policy('telemetry', INTERVAL '30 days');
SELECT add_retention_policy('events', INTERVAL '90 days');

-- ─────────────────────────── Convenience view ────────────────────────
-- Latest reading per device — used by the dashboard map & device manager.
-- Bounded to recent data so the DISTINCT ON only scans the latest chunk
-- (an unbounded scan over a multi-GB hypertable would jam the connection pool).
CREATE VIEW latest_telemetry AS
SELECT DISTINCT ON (t.device_id)
       t.device_id, t.district, t.sensor_type, t.value, t.payload, t.status, t.time,
       d.lat, d.lon
FROM telemetry t
JOIN devices d USING (device_id)
WHERE t.time > now() - INTERVAL '3 minutes'
ORDER BY t.device_id, t.time DESC;
