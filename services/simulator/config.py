"""Simulator configuration loaded from environment variables."""
import os


def _int(name: str, default: int) -> int:
    return int(os.getenv(name, default))


def _float(name: str, default: float) -> float:
    return float(os.getenv(name, default))


MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
MQTT_PORT = _int("MQTT_PORT", 1883)
MQTT_USER = os.getenv("MQTT_SIM_USER", "simulator")
MQTT_PASSWORD = os.getenv("MQTT_SIM_PASSWORD", "simulator_pass")

TOTAL_DEVICES = _int("SIM_TOTAL_DEVICES", 10000)
DISTRICTS = _int("SIM_DISTRICTS", 6)
PUBLISH_INTERVAL = _float("SIM_PUBLISH_INTERVAL_SEC", 5.0)
FAILURE_RATE = _float("SIM_FAILURE_RATE", 0.002)      # chance/tick a device turns faulty
ANOMALY_RATE = _float("SIM_ANOMALY_RATE", 0.01)       # chance/tick a reading is anomalous
SEED = _int("SIM_SEED", 42)

DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql://smartcity:smartcity_pass@localhost:5432/smartcity"
)

# Relative share of each sensor type across the city's device fleet.
SENSOR_WEIGHTS = {
    "parking": 0.30,
    "lighting": 0.20,
    "traffic": 0.10,
    "airquality": 0.08,
    "noise": 0.08,
    "energy": 0.08,
    "water": 0.08,
    "waste": 0.06,
    "weather": 0.02,
}

# District centres mirror infra/timescaledb/init/01-schema.sql.
DISTRICT_CENTERS = {
    "district1": (36.8065, 10.1815),
    "district2": (36.8210, 10.1650),
    "district3": (36.7920, 10.2000),
    "district4": (36.8300, 10.1900),
    "district5": (36.7850, 10.1700),
    "district6": (36.8150, 10.2100),
}
