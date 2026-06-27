"""Smart City Digital Twin — virtual IoT device simulator.

Publishes telemetry for thousands of virtual sensors to MQTT on the topic
hierarchy:  city/{district}/{sensor_type}/{device_id}

Devices are *desynchronised* — each has its own next-publish time jittered
across the interval — so the broker sees a steady stream rather than a
thundering herd every N seconds.
"""
from __future__ import annotations

import json
import random
import signal
import sys
import time

import paho.mqtt.client as mqtt

import config
from fleet import build_fleet
from registry import register_fleet

_running = True
# device_id -> Sensor, used by the command (downlink) callback.
FLEET_BY_ID: dict = {}


def _stop(*_):
    global _running
    _running = False


def _on_connect(client, userdata, flags, reason_code, properties=None):
    # Subscribe to operator commands for every device: city/+/+/+/cmd
    client.subscribe("city/+/+/+/cmd", qos=1)
    print("[mqtt] subscribed to command topics (city/+/+/+/cmd)", flush=True)


def _on_message(client, userdata, msg):
    # Topic: city/{district}/{type}/{device_id}/cmd
    parts = msg.topic.split("/")
    if len(parts) != 5 or parts[-1] != "cmd":
        return
    device_id = parts[3]
    sensor = FLEET_BY_ID.get(device_id)
    if sensor is None:
        return
    try:
        payload = json.loads(msg.payload.decode())
    except (ValueError, UnicodeDecodeError):
        return
    command = payload.get("command")
    result = sensor.apply_command(command, payload.get("params"))
    print(f"[cmd] {device_id} <- {command} :: {result}", flush=True)


def connect_mqtt() -> mqtt.Client:
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id="city-simulator",
        protocol=mqtt.MQTTv311,
    )
    client.username_pw_set(config.MQTT_USER, config.MQTT_PASSWORD)
    client.max_queued_messages_set(0)         # unlimited internal queue
    client.max_inflight_messages_set(1000)
    client.on_connect = _on_connect
    client.on_message = _on_message

    for attempt in range(30):
        try:
            client.connect(config.MQTT_HOST, config.MQTT_PORT, keepalive=60)
            print(f"[mqtt] connected to {config.MQTT_HOST}:{config.MQTT_PORT}", flush=True)
            client.loop_start()
            return client
        except Exception as exc:  # noqa: BLE001
            print(f"[mqtt] connect failed ({attempt+1}/30): {exc}", flush=True)
            time.sleep(2)
    raise RuntimeError("Could not connect to MQTT broker")


def topic_for(sensor) -> str:
    return f"city/{sensor.district}/{sensor.sensor_type}/{sensor.device_id}"


def main():
    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)

    rng = random.Random(config.SEED)
    print(f"[sim] building fleet of {config.TOTAL_DEVICES} devices...", flush=True)
    fleet = build_fleet(rng)
    FLEET_BY_ID.update({s.device_id: s for s in fleet})
    print(f"[sim] fleet ready: {len(fleet)} devices", flush=True)

    register_fleet(fleet)

    client = connect_mqtt()

    interval = config.PUBLISH_INTERVAL
    now = time.time()
    # Stagger initial publish times across the first interval.
    schedule = [now + rng.uniform(0, interval) for _ in fleet]

    published = 0
    last_report = now
    tick = 0.25  # scheduler resolution (s)

    print("[sim] streaming telemetry... (Ctrl-C to stop)", flush=True)
    while _running:
        now = time.time()
        for i, sensor in enumerate(fleet):
            if schedule[i] <= now:
                sensor.maybe_fail(config.FAILURE_RATE)
                reading = sensor.sample(config.ANOMALY_RATE)
                # QoS 1 for telemetry; retained false (high-frequency data).
                client.publish(topic_for(sensor), json.dumps(reading), qos=1, retain=False)
                published += 1
                iv = sensor.interval_override or interval
                schedule[i] = now + iv * rng.uniform(0.9, 1.1)

        if now - last_report >= 10:
            rate = published / (now - last_report)
            faulty = sum(1 for s in fleet if s.status == "faulty")
            print(f"[sim] {rate:6.0f} msg/s | total={published} | faulty={faulty}",
                  flush=True)
            published = 0
            last_report = now

        time.sleep(tick)

    print("[sim] shutting down...", flush=True)
    client.loop_stop()
    client.disconnect()
    sys.exit(0)


if __name__ == "__main__":
    main()
