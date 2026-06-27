# 🏙️ Smart City Digital Twin

An enterprise-grade, **fully virtual** smart-city IoT platform — a digital twin of an
entire city driven by thousands of simulated sensors, real-time stream processing,
time-series storage, machine-learning analytics, and a professional operations dashboard.

No physical hardware required. `docker compose up` brings the whole city to life.

---

## ✨ What it demonstrates

| Capability | Implementation |
|---|---|
| Large-scale IoT simulation | Python simulator → **10,000+** virtual devices, 9 sensor types, 6 districts |
| MQTT communication | **Mosquitto** broker with per-user auth, ACLs, QoS, topic hierarchy |
| Real-time event processing | **Node-RED** — validation, batching, business rules, alerting |
| Time-series storage | **TimescaleDB** hypertables, continuous aggregates, compression, retention |
| AI / predictive analytics | **FastAPI** + scikit-learn — forecasting, anomaly detection, failure prediction |
| Visualization | **Next.js** dashboard — live KPIs, interactive map, heatmaps, charts |
| Operational dashboards | **Grafana** provisioned with a TimescaleDB datasource + dashboard |
| Security | JWT auth, 4-tier RBAC, MQTT auth, audit logs |
| Alerting | Email + SMS (Twilio) with severity-based routing, incident workflow |
| DevOps | Dockerized services, Docker Compose, CI pipeline |

---

## 🧭 Architecture

```
 ┌──────────────┐   MQTT    ┌──────────────┐  validate/   ┌──────────────┐
 │  Simulator   │  publish  │  Mosquitto   │  rules/batch │   Node-RED   │
 │ 10k devices  │ ────────► │   broker     │ ───────────► │  processing  │
 └──────┬───────┘  city/#   └──────────────┘              └──────┬───────┘
        │ register devices                          HTTP ingest  │ alerts
        ▼                                                        ▼
 ┌──────────────────────────────────────────────┐      ┌──────────────────┐
 │            TimescaleDB / PostgreSQL           │◄─────│   AI service     │
 │  telemetry · events · alerts · devices · RBAC │      │ FastAPI + ML     │
 └───────────────┬───────────────────────┬──────┘      └────────┬─────────┘
                 │                        │                      │ REST + JWT
            ┌────▼─────┐            ┌─────▼──────┐        ┌───────▼────────┐
            │ Grafana  │            │  (queries) │        │  Next.js dash  │
            └──────────┘            └────────────┘        └────────────────┘
```

**Topic hierarchy:** `city/{district}/{sensor_type}/{device_id}`
e.g. `city/district1/airquality/airquality-00042`

---

## 🚀 Quick start

```bash
cd smart-city-digital-twin
cp .env.example .env          # adjust secrets/credentials if you like
docker compose up -d --build  # or: make up
```

First boot builds images and provisions the DB schema, MQTT users, default app
users and Node-RED flows. Give it ~60–90s, then open:

| Service | URL | Login |
|---|---|---|
| **Dashboard** | http://localhost:3000 | `admin` / `admin123` |
| **AI API (Swagger)** | http://localhost:8000/docs | bearer JWT |
| **Node-RED** | http://localhost:1880 | — |
| **Grafana** | http://localhost:3001 | `admin` / `admin` |
| **Mailpit** (alert inbox) | http://localhost:8025 | — |
| **MQTT** | `localhost:1883` (TCP), `:9001` (WS) | see `.env` |

> 💡 Running on a smaller machine? Lower the device count:
> `make sim-scale N=2000` (or set `SIM_TOTAL_DEVICES` in `.env`).

---

## 👥 Roles & demo accounts

| Username | Password | Role | Can |
|---|---|---|---|
| `admin` | `admin123` | Super Admin | everything |
| `operator` | `operator123` | City Operator | + ack/resolve alerts, send device commands |
| `analyst` | `analyst123` | Analyst | + AI analytics & forecasts |
| `viewer` | `viewer123` | Viewer | read-only dashboards |

RBAC is enforced in the API (`require_role`) and reflected in the UI.

---

## 📡 Sensor models

Air quality · Weather · Smart parking · Street lighting · Traffic · Water meters ·
Energy meters · Noise · Waste bins.

Each model produces **temporally coherent** readings — diurnal cycles, rush-hour
peaks, district bias (the Industrial district is dirtier & louder), cumulative
meters, plus injected **failures** and **anomalies** (pollution spikes, water
leaks, energy surges, gridlock, bin overflow…).

---

## ⚙️ Business rules (Node-RED)

| Rule | Condition | Severity |
|---|---|---|
| High pollution | AQI ≥ 150 (≥ 250 critical) | high / critical |
| Traffic congestion | congestion ≥ 90% | high |
| Water leak | flow ≥ 30 L/min & pressure ≤ 1.8 bar | high |
| Abnormal energy | power ≥ 40 kW | high |
| Noise pollution | ≥ 90 dB | medium |
| Bin overflow | fill ≥ 95% | medium |
| Stuck parking sensor | occupied > 24h | low |

Alerts are de-duplicated with a 5-minute per-device cooldown and routed to
email/SMS by severity (`medium`+ → email, `critical` → email + SMS). Emails are
delivered over real SMTP to the bundled **Mailpit** server and viewable at
http://localhost:8025. Point `SMTP_*` in `.env` at Gmail/SendGrid/SES (with
`SMTP_TLS=true`) to send to real mailboxes. Notifications are dispatched on a
background thread so SMTP latency never blocks alert ingestion.

---

## 🤖 AI & analytics endpoints

| Endpoint | Description | Model |
|---|---|---|
| `GET /analytics/forecast/traffic` | 24h congestion forecast | GradientBoosting on cyclical time features |
| `GET /analytics/forecast/pollution` | AQI forecast | ″ |
| `GET /analytics/forecast/energy` | demand forecast | ″ |
| `GET /analytics/anomalies?sensor_type=` | live outliers | IsolationForest |
| `GET /analytics/failures` | at-risk devices | logistic risk model |

Models train lazily from the TimescaleDB continuous aggregates and fall back to
seasonal-naive estimates until enough history accumulates.

---

## 🗄️ Data model (TimescaleDB)

- `telemetry` — hypertable (1-day chunks), GIN-indexed JSONB payload, 30-day
  retention, compression after 2 days.
- `telemetry_5m`, `telemetry_hourly` — continuous aggregates for dashboards & ML.
- `devices` — registry with geo-coordinates, status, firmware, last-seen.
- `alerts`, `events`, `users`, `audit_logs`, `districts`.

---

## 🧱 Project layout

```
smart-city-digital-twin/
├── docker-compose.yml          # full-stack orchestration
├── .env.example                # all configuration
├── Makefile                    # up / down / logs / sim-scale …
├── infra/
│   ├── mosquitto/config/       # broker conf, ACL, user-provisioning entrypoint
│   ├── timescaledb/init/       # schema + seed (runs on first boot)
│   ├── node-red/               # flow generator + provisioned flows/settings
│   └── grafana/provisioning/   # datasource + dashboard
└── services/
    ├── simulator/              # Python virtual-device fleet
    ├── ai-service/             # FastAPI + ML + auth + alerting
    └── dashboard/              # Next.js operations console
```

---

## 🔧 Common commands

```bash
make up            # build + start everything
make logs          # tail all logs
make ps            # service status
make sim-scale N=2000   # rescale the device fleet live
make down          # stop
make clean         # stop + wipe volumes (destroys data)
```

---

## 🔐 Production hardening checklist

- Change every credential in `.env`; set a strong `JWT_SECRET` and a real
  Node-RED `credentialSecret`.
- Put the AI service & Node-RED behind a reverse proxy with TLS; restrict the
  unauthenticated internal `/ingest` and `/alerts` ingestion routes to the
  Docker network only.
- Enable Mosquitto TLS listeners and per-device credentials.
- Scope CORS to the dashboard origin.
- Add Postgres backups and TimescaleDB tuning for your retention needs.

---

## 📝 Notes

- The dashboard polls the API for near-real-time updates; the broker also exposes
  a WebSocket listener (`:9001`) for true push-based live tiles as an extension.
- Telemetry persistence is intentionally routed **through Node-RED** (validation +
  rules + batched ingestion) to showcase the processing layer; for very high device
  counts you would scale Node-RED horizontally or add a dedicated stream processor.
