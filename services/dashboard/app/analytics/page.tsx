"use client";

import { useState } from "react";
import useSWR from "swr";
import {
  Area, AreaChart, ResponsiveContainer, Tooltip, XAxis, YAxis, CartesianGrid,
} from "recharts";
import Shell from "@/components/Shell";
import { fetcher, getUser, hasRole } from "@/lib/api";

const FORECASTS = [
  { key: "traffic", label: "Traffic Congestion", color: "#ea580c" },
  { key: "pollution", label: "Pollution (AQI)", color: "#0d9488" },
  { key: "energy", label: "Energy Demand", color: "#7c3aed" },
];

const fmt = (t: string) => new Date(t).toLocaleTimeString([], { hour: "2-digit" });

function Locked() {
  return <div className="chart-empty">Requires Analyst role or higher</div>;
}

function ForecastCard() {
  const [target, setTarget] = useState("traffic");
  const meta = FORECASTS.find((f) => f.key === target)!;
  const { data, error } = useSWR(`/analytics/forecast/${target}?horizon_hours=24`, fetcher);
  const rows = (data?.points || []).map((p: any) => ({ t: fmt(p.ts), v: p.value }));

  return (
    <div className="card">
      <div className="card-head">
        <span className="card-title">24-Hour Forecast</span>
        <select className="select" value={target} onChange={(e) => setTarget(e.target.value)}>
          {FORECASTS.map((f) => <option key={f.key} value={f.key}>{f.label}</option>)}
        </select>
      </div>
      {error ? <Locked /> : (
        <>
          <ResponsiveContainer width="100%" height={240}>
            <AreaChart data={rows} margin={{ top: 4, right: 6, bottom: 0, left: -16 }}>
              <defs>
                <linearGradient id="g" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor={meta.color} stopOpacity={0.35} />
                  <stop offset="100%" stopColor={meta.color} stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid stroke="#e4e9f2" strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="t" stroke="#6c7a93" fontSize={11} tickLine={false} axisLine={false} minTickGap={24} />
              <YAxis stroke="#6c7a93" fontSize={11} tickLine={false} axisLine={false} width={42} />
              <Tooltip contentStyle={{ background: "#ffffff", border: "1px solid #d2dae8", borderRadius: 8, fontSize: 12, boxShadow: "0 4px 14px rgba(16,24,40,.08)" }} />
              <Area type="monotone" dataKey="v" stroke={meta.color} fill="url(#g)" strokeWidth={2} isAnimationActive={false} />
            </AreaChart>
          </ResponsiveContainer>
          <div className="muted" style={{ marginTop: 8 }}>
            Model: <b style={{ color: "var(--text-2)" }}>{data?.model}</b> · Unit: {data?.unit}
          </div>
        </>
      )}
    </div>
  );
}

function AnomalyCard() {
  const [sensor, setSensor] = useState("airquality");
  const { data, error } = useSWR(`/analytics/anomalies?sensor_type=${sensor}&window_minutes=60`, fetcher, {
    refreshInterval: 20000,
  });
  return (
    <div className="card">
      <div className="card-head">
        <span className="card-title">Anomaly Detection</span>
        <select className="select" value={sensor} onChange={(e) => setSensor(e.target.value)}>
          {["airquality", "energy", "water", "traffic", "noise"].map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
      </div>
      {error ? <Locked /> : (
        <div className="table-wrap">
          <table>
            <thead><tr><th>Device</th><th>District</th><th>Value</th><th>Score</th></tr></thead>
            <tbody>
              {(data?.anomalies || []).map((a: any, i: number) => (
                <tr key={i}>
                  <td className="mono">{a.device_id}</td>
                  <td>{a.district}</td>
                  <td style={{ color: "var(--teal)", fontWeight: 600 }}>{a.value}</td>
                  <td>{a.score}</td>
                </tr>
              ))}
              {data && data.anomalies.length === 0 && (
                <tr><td colSpan={4} className="muted">No anomalies in the last hour.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      )}
      <div className="muted" style={{ marginTop: 10 }}>Method: IsolationForest (unsupervised)</div>
    </div>
  );
}

function FailureCard() {
  const { data, error } = useSWR("/analytics/failures?limit=12", fetcher, { refreshInterval: 20000 });
  const risk = (p: number) => (p > 0.6 ? "critical" : p > 0.3 ? "high" : "low");
  return (
    <div className="card">
      <div className="card-head"><span className="card-title">Predictive Maintenance — At-Risk Devices</span></div>
      {error ? <Locked /> : (
        <div className="table-wrap">
          <table>
            <thead><tr><th>Device</th><th>Type</th><th>District</th><th>Failure Risk</th><th>Fault Rate</th><th>Battery</th><th>Silent</th></tr></thead>
            <tbody>
              {(data?.at_risk_devices || []).map((d: any) => (
                <tr key={d.device_id}>
                  <td className="mono">{d.device_id}</td>
                  <td style={{ textTransform: "capitalize" }}>{d.sensor_type}</td>
                  <td>{d.district}</td>
                  <td><span className={"pill " + risk(d.failure_probability)}>{(d.failure_probability * 100).toFixed(0)}%</span></td>
                  <td>{(d.fault_rate * 100).toFixed(0)}%</td>
                  <td>{d.battery_pct != null ? d.battery_pct + "%" : "—"}</td>
                  <td>{d.hours_silent}h</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export default function AnalyticsPage() {
  const isAnalyst = hasRole(getUser()?.role, "analyst");
  return (
    <Shell
      title="AI & Predictive Analytics"
      subtitle="Forecasting, anomaly detection and predictive maintenance"
    >
      {!isAnalyst && (
        <div className="notice" style={{ marginBottom: 18 }}>
          Your role has limited analytics access. Sign in as <b>analyst</b> or <b>admin</b> for full predictions.
        </div>
      )}
      <div className="grid cols-2" style={{ marginBottom: 18 }}>
        <ForecastCard />
        <AnomalyCard />
      </div>
      <FailureCard />
    </Shell>
  );
}
