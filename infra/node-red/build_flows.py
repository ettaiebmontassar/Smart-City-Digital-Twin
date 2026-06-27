#!/usr/bin/env python3
"""Generates Node-RED flows.json for the Smart City processing pipeline.

Keeping the flow in a generator means the (long) function-node source stays
readable and correctly escaped. Re-run after edits:  python3 build_flows.py
"""
import json
import os

VALIDATE = r"""
// Validate & normalize an incoming MQTT telemetry frame.
const p = msg.payload;
if (!p || typeof p !== 'object' || !p.device_id) { return null; }
const parts = (msg.topic || '').split('/');   // city/{district}/{type}/{device}
const reading = {
    ts: p.ts || new Date().toISOString(),
    device_id: p.device_id,
    district: p.district || parts[1] || 'unknown',
    sensor_type: p.sensor_type || parts[2] || 'unknown',
    value: (p.value === undefined ? null : p.value),
    status: p.status || 'ok',
    metrics: p.metrics || {}
};
msg.reading = reading;
return msg;
"""

BUFFER = r"""
// Accumulate readings and flush as a batch (size- or time-triggered) to the
// ingestion API. Keeps DB round-trips ~10/s instead of thousands.
let buf = flow.get('buf') || [];
if (msg.flush === true) {
    if (buf.length === 0) { return null; }
    flow.set('buf', []);
    return { payload: buf, headers: { 'Content-Type': 'application/json' } };
}
if (msg.reading) { buf.push(msg.reading); }
if (buf.length >= 500) {
    flow.set('buf', []);
    return { payload: buf, headers: { 'Content-Type': 'application/json' } };
}
flow.set('buf', buf);
return null;
"""

RULES = r"""
// Business rules → raise alerts. A per-(device,rule) cooldown prevents flooding
// the alerts table when a value sits above threshold for many frames.
const r = msg.reading;
if (!r) { return null; }
const m = r.metrics || {};
const now = Date.now();
const COOLDOWN = 300000; // 5 min

function fire(rule, level, message, value, threshold) {
    const key = 'cd_' + r.device_id + ':' + rule;
    const last = flow.get(key) || 0;
    if (now - last < COOLDOWN) { return null; }
    flow.set(key, now);
    return { payload: {
        device_id: r.device_id, district: r.district, sensor_type: r.sensor_type,
        rule: rule, level: level, message: message, value: value, threshold: threshold
    }, headers: { 'Content-Type': 'application/json' } };
}

// Track per-district parking occupancy to feed the aggregate "area full" rule.
if (r.sensor_type === 'parking' && m.occupied !== undefined && m.occupied !== null) {
    const pk = flow.get('parking') || {};
    const d = pk[r.district] || {};
    d[r.device_id] = m.occupied === 1 ? 1 : 0;
    pk[r.district] = d;
    flow.set('parking', pk);
}

let out = null;
switch (r.sensor_type) {
    case 'airquality':
        if (m.aqi >= 250)      out = fire('high_pollution', 'critical', 'Hazardous air quality: AQI ' + m.aqi, m.aqi, 250);
        else if (m.aqi >= 150) out = fire('high_pollution', 'high', 'Unhealthy air quality: AQI ' + m.aqi, m.aqi, 150);
        break;
    case 'traffic':
        if (m.congestion >= 90) out = fire('traffic_congestion', 'high', 'Severe congestion ' + m.congestion + '% (avg speed ' + m.avg_speed + ' km/h)', m.congestion, 90);
        break;
    case 'water':
        if (m.flow_rate >= 30 && m.pressure_bar <= 1.8) out = fire('water_leak', 'high', 'Suspected leak: ' + m.flow_rate + ' L/min @ ' + m.pressure_bar + ' bar', m.flow_rate, 30);
        break;
    case 'energy':
        if (m.power_kw >= 40) out = fire('abnormal_energy', 'high', 'Abnormal power draw ' + m.power_kw + ' kW', m.power_kw, 40);
        break;
    case 'noise':
        if (m.noise_db >= 90) out = fire('noise_pollution', 'medium', 'High noise level ' + m.noise_db + ' dB', m.noise_db, 90);
        break;
    case 'waste':
        if (m.fill_level >= 95) out = fire('bin_overflow', 'medium', 'Waste bin almost full: ' + m.fill_level + '%', m.fill_level, 95);
        break;
    case 'parking':
        if (m.duration_min >= 1440) out = fire('parking_sensor_stuck', 'low', 'Parking sensor possibly stuck (' + m.duration_min + ' min)', m.duration_min, 1440);
        break;
    case 'lighting':
        if (r.status === 'anomaly') out = fire('lighting_fault', 'low', 'Street light fault detected', m.power_w, null);
        break;
}
return out;
"""

PARKING_FULL = r"""
// Aggregate rule: raise an alert when a district's parking is near capacity.
// Runs on a timer over the occupancy map maintained by the rules node.
const pk = flow.get('parking') || {};
const now = Date.now();
const COOLDOWN = 600000;   // 10 min per district
const THRESHOLD = 0.85;    // 85% occupied
const MIN_SENSORS = 10;    // ignore districts with too few bays sampled
const out = [];

for (const district in pk) {
    const bays = pk[district];
    const ids = Object.keys(bays);
    if (ids.length < MIN_SENSORS) { continue; }
    const occupied = ids.reduce((s, id) => s + (bays[id] ? 1 : 0), 0);
    const rate = occupied / ids.length;
    if (rate < THRESHOLD) { continue; }

    const key = 'pfull_' + district;
    const last = flow.get(key) || 0;
    if (now - last < COOLDOWN) { continue; }
    flow.set(key, now);

    const pct = Math.round(rate * 100);
    out.push({
        payload: {
            district: district,
            sensor_type: 'parking',
            rule: 'parking_area_full',
            level: rate >= 0.95 ? 'high' : 'medium',
            message: 'Parking near capacity in ' + district + ': ' + pct +
                     '% occupied (' + occupied + '/' + ids.length + ' bays)',
            value: pct,
            threshold: 85
        },
        headers: { 'Content-Type': 'application/json' }
    });
}
// All district alerts on a single output.
return [out];
"""

flows = [
    {"id": "tab1", "type": "tab", "label": "Smart City Processing",
     "disabled": False, "info": "Ingest MQTT telemetry, validate, persist (batched) and evaluate business rules."},

    {"id": "broker1", "type": "mqtt-broker", "name": "mosquitto",
     "broker": "mosquitto", "port": "1883", "clientid": "node-red-sc",
     "autoConnect": True, "usetls": False, "protocolVersion": "4",
     "keepalive": "60", "cleansession": True, "birthTopic": "", "birthQos": "0",
     "birthPayload": "", "closeTopic": "", "closeQos": "0", "closePayload": "",
     "willTopic": "", "willQos": "0", "willPayload": ""},

    {"id": "mqttin", "type": "mqtt in", "z": "tab1", "name": "city/# (telemetry)",
     "topic": "city/#", "qos": "1", "datatype": "json", "broker": "broker1",
     "nl": False, "rap": True, "rh": 0, "inputs": 0, "x": 150, "y": 120,
     "wires": [["fvalidate"]]},

    {"id": "fvalidate", "type": "function", "z": "tab1", "name": "validate & normalize",
     "func": VALIDATE, "outputs": 1, "noerr": 0, "initialize": "", "finalize": "",
     "libs": [], "x": 380, "y": 120, "wires": [["fbuffer", "frules"]]},

    {"id": "flush", "type": "inject", "z": "tab1", "name": "flush every 2s",
     "props": [{"p": "flush", "v": "true", "vt": "bool"}], "repeat": "2",
     "crontab": "", "once": False, "onceDelay": 0.1, "topic": "",
     "x": 150, "y": 200, "wires": [["fbuffer"]]},

    {"id": "fbuffer", "type": "function", "z": "tab1", "name": "batch buffer",
     "func": BUFFER, "outputs": 1, "noerr": 0, "initialize": "", "finalize": "",
     "libs": [], "x": 620, "y": 160, "wires": [["httpInsert"]]},

    {"id": "httpInsert", "type": "http request", "z": "tab1",
     "name": "POST /ingest/telemetry", "method": "POST", "ret": "obj",
     "paytoqs": "ignore", "url": "http://ai-service:8000/ingest/telemetry",
     "persist": True, "tls": "", "proxy": "", "authType": "",
     "x": 880, "y": 160, "wires": [["insertDbg"]]},

    {"id": "frules", "type": "function", "z": "tab1", "name": "business rules",
     "func": RULES, "outputs": 1, "noerr": 0, "initialize": "", "finalize": "",
     "libs": [], "x": 620, "y": 280, "wires": [["httpAlert"]]},

    {"id": "httpAlert", "type": "http request", "z": "tab1",
     "name": "POST /alerts", "method": "POST", "ret": "obj", "paytoqs": "ignore",
     "url": "http://ai-service:8000/alerts", "persist": True, "tls": "",
     "proxy": "", "authType": "", "x": 870, "y": 280, "wires": [["alertDbg"]]},

    {"id": "insertDbg", "type": "debug", "z": "tab1", "name": "ingest result",
     "active": False, "tosidebar": True, "complete": "payload", "targetType": "msg",
     "x": 1120, "y": 160, "wires": []},

    {"id": "alertDbg", "type": "debug", "z": "tab1", "name": "alert result",
     "active": True, "tosidebar": True, "complete": "payload", "targetType": "msg",
     "x": 1110, "y": 280, "wires": []},

    {"id": "parkingTick", "type": "inject", "z": "tab1", "name": "parking check every 30s",
     "props": [{"p": "trigger", "v": "parking", "vt": "str"}], "repeat": "30",
     "crontab": "", "once": True, "onceDelay": "20", "topic": "",
     "x": 170, "y": 440, "wires": [["parkingFull"]]},

    {"id": "parkingFull", "type": "function", "z": "tab1", "name": "rule: parking area full",
     "func": PARKING_FULL, "outputs": 1, "noerr": 0, "initialize": "", "finalize": "",
     "libs": [], "x": 470, "y": 440, "wires": [["httpAlert"]]},

    {"id": "catch1", "type": "catch", "z": "tab1", "name": "errors", "scope": None,
     "uncaught": False, "x": 620, "y": 360, "wires": [["catchDbg"]]},

    {"id": "catchDbg", "type": "debug", "z": "tab1", "name": "flow errors",
     "active": True, "tosidebar": True, "complete": "true", "targetType": "full",
     "x": 850, "y": 360, "wires": []},
]

out_dir = os.path.join(os.path.dirname(__file__), "data")
os.makedirs(out_dir, exist_ok=True)
with open(os.path.join(out_dir, "flows.json"), "w") as f:
    json.dump(flows, f, indent=2)
print("wrote", os.path.join(out_dir, "flows.json"))
