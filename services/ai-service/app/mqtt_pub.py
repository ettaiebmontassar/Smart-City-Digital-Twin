"""Lightweight MQTT publisher for downlink device commands.

A single long-lived paho client is shared across requests. Publishing to
``city/{district}/{type}/{id}/cmd`` is what makes the digital twin interactive:
operators act from the dashboard → broker → simulator → the device reacts.
"""
from __future__ import annotations

import json
import os
import threading
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt

_client: mqtt.Client | None = None
_lock = threading.Lock()


def _get_client() -> mqtt.Client:
    global _client
    with _lock:
        if _client is not None:
            return _client
        c = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id=f"ai-service-pub-{int(time.time())}",
        )
        c.username_pw_set(
            os.getenv("MQTT_USER", "admin"), os.getenv("MQTT_PASSWORD", "admin_pass")
        )
        c.connect(os.getenv("MQTT_HOST", "mosquitto"), int(os.getenv("MQTT_PORT", "1883")), 60)
        c.loop_start()
        _client = c
        return _client


def publish_command(topic: str, command: str, params: dict) -> dict:
    """Publish a command frame; returns the payload that was sent."""
    payload = {
        "command": command,
        "params": params or {},
        "ts": datetime.now(timezone.utc).isoformat(),
    }
    client = _get_client()
    info = client.publish(topic, json.dumps(payload), qos=1, retain=False)
    info.wait_for_publish(timeout=5)
    return payload
