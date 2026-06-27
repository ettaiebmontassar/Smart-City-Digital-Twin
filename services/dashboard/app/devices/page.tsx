"use client";

import { useState } from "react";
import useSWR from "swr";
import Shell from "@/components/Shell";
import { api, fetcher, getUser, hasRole } from "@/lib/api";

const TYPES = ["airquality", "weather", "parking", "lighting", "traffic", "water", "energy", "noise", "waste"];

export default function DevicesPage() {
  const [type, setType] = useState("");
  const [district, setDistrict] = useState("");
  const qs = new URLSearchParams({ limit: "300" });
  if (type) qs.set("sensor_type", type);
  if (district) qs.set("district", district);

  const { data: stats } = useSWR("/devices/stats", fetcher, { refreshInterval: 10000 });
  const { data: districts } = useSWR("/kpi/districts", fetcher);
  const { data: devices, mutate } = useSWR(`/devices?${qs.toString()}`, fetcher, { refreshInterval: 8000 });

  const canControl = hasRole(getUser()?.role, "city_operator");
  const [flash, setFlash] = useState<{ ok: boolean; msg: string } | null>(null);

  async function sendCommand(id: string, command: string, params: any = {}) {
    try {
      const res = await api(`/devices/${id}/command`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ command, params }),
      });
      setFlash({ ok: true, msg: `Command "${command}" published to ${id} → ${res.topic}` });
    } catch (e: any) {
      setFlash({ ok: false, msg: `Failed: ${e.message}` });
    }
    setTimeout(() => setFlash(null), 4500);
    setTimeout(() => mutate(), 6000);
  }

  function Actions({ d }: { d: any }) {
    if (!canControl) return <span className="muted">—</span>;
    return (
      <div className="row" style={{ gap: 6 }}>
        {d.sensor_type === "lighting" && (
          <>
            <button className="btn ghost sm" onClick={() => sendCommand(d.device_id, "turn_off")}>Off</button>
            <button className="btn ghost sm" onClick={() => sendCommand(d.device_id, "turn_on")}>On</button>
            <button className="btn ghost sm" onClick={() => sendCommand(d.device_id, "set_brightness", { value: 50 })}>50%</button>
          </>
        )}
        <button className="btn ghost sm" onClick={() => sendCommand(d.device_id, "restart")}>Restart</button>
        <button className="btn ghost sm" onClick={() => sendCommand(d.device_id, "simulate_fault", { ticks: 15 })}>Inject Fault</button>
      </div>
    );
  }

  const statusColor: Record<string, string> = { active: "#34d399", faulty: "#f87171", offline: "#7e8aa0" };

  return (
    <Shell
      title="Device Management"
      subtitle="Inventory, health and remote control of the virtual fleet"
    >
      <div className="grid cards" style={{ marginBottom: 18 }}>
        <div className="kpi">
          <div className="kpi-label">Registered</div>
          <div className="kpi-value accent">{stats?.total?.toLocaleString() ?? "—"}</div>
          <div className="kpi-foot">Total devices</div>
        </div>
        {(stats?.by_status || []).map((s: any) => (
          <div className="kpi" key={s.status}>
            <div className="kpi-label">
              <span className="kpi-dot" style={{ background: statusColor[s.status] || "#7e8aa0" }} />{s.status}
            </div>
            <div className="kpi-value">{Number(s.count).toLocaleString()}</div>
            <div className="kpi-foot">{Math.round((s.count / (stats?.total || 1)) * 100)}% of fleet</div>
          </div>
        ))}
      </div>

      <div className="card">
        <div className="toolbar">
          <span className="field-label">Type</span>
          <select className="select" value={type} onChange={(e) => setType(e.target.value)}>
            <option value="">All sensor types</option>
            {TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
          <span className="field-label">District</span>
          <select className="select" value={district} onChange={(e) => setDistrict(e.target.value)}>
            <option value="">All districts</option>
            {(districts || []).map((d: any) => <option key={d.id} value={d.id}>{d.name}</option>)}
          </select>
          <span className="muted spacer">
            {canControl ? "Remote control enabled" : "Read-only role"}
          </span>
        </div>

        {flash && (
          <div className={"notice " + (flash.ok ? "ok" : "err")} style={{ marginBottom: 14 }}>
            {flash.msg}
          </div>
        )}

        <div className="table-wrap">
          <table>
            <thead>
              <tr><th>Device ID</th><th>Type</th><th>District</th><th>Status</th><th>Firmware</th><th>Last Seen</th><th>Control</th></tr>
            </thead>
            <tbody>
              {(devices || []).map((d: any) => (
                <tr key={d.device_id}>
                  <td className="mono">{d.device_id}</td>
                  <td style={{ textTransform: "capitalize" }}>{d.sensor_type}</td>
                  <td>{d.district}</td>
                  <td><span className={"pill " + d.status}>{d.status}</span></td>
                  <td className="muted">{d.firmware}</td>
                  <td className="muted">{d.last_seen ? new Date(d.last_seen).toLocaleTimeString() : "never"}</td>
                  <td><Actions d={d} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </Shell>
  );
}
