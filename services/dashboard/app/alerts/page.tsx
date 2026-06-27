"use client";

import { useState } from "react";
import useSWR from "swr";
import Shell from "@/components/Shell";
import { api, fetcher, getUser, hasRole } from "@/lib/api";

const LEVELS = ["critical", "high", "medium", "low"] as const;

export default function AlertsPage() {
  const [status, setStatus] = useState("");
  const [level, setLevel] = useState("");
  const qs = new URLSearchParams();
  if (status) qs.set("status", status);
  if (level) qs.set("level", level);
  qs.set("limit", "100");

  const { data: alerts, mutate } = useSWR(`/alerts?${qs.toString()}`, fetcher, { refreshInterval: 5000 });
  const { data: summary } = useSWR("/alerts/summary", fetcher, { refreshInterval: 5000 });
  const canManage = hasRole(getUser()?.role, "city_operator");

  async function act(id: number, action: "acknowledge" | "resolve") {
    await api(`/alerts/${id}/${action}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ note: "" }),
    });
    mutate();
  }

  const count = (lv: string) =>
    (summary?.by_level || []).find((r: any) => r.level === lv)?.count ?? 0;

  return (
    <Shell
      title="Alert & Incident Management"
      subtitle="Triage, acknowledge and resolve automated alerts"
    >
      <div className="grid cards" style={{ marginBottom: 18 }}>
        <div className="kpi">
          <div className="kpi-label">Open Incidents</div>
          <div className="kpi-value">{summary?.open_total ?? "—"}</div>
          <div className="kpi-foot">Across all severities</div>
        </div>
        {LEVELS.map((lv) => (
          <div className="kpi" key={lv}>
            <div className="kpi-label">{lv}</div>
            <div className="kpi-value">{count(lv)}</div>
            <div className="kpi-foot"><span className={"pill " + lv}>{lv}</span></div>
          </div>
        ))}
      </div>

      <div className="card">
        <div className="toolbar">
          <span className="field-label">Status</span>
          <select className="select" value={status} onChange={(e) => setStatus(e.target.value)}>
            <option value="">All</option>
            <option value="open">Open</option>
            <option value="acknowledged">Acknowledged</option>
            <option value="resolved">Resolved</option>
          </select>
          <span className="field-label">Severity</span>
          <select className="select" value={level} onChange={(e) => setLevel(e.target.value)}>
            <option value="">All</option>
            {LEVELS.map((l) => <option key={l} value={l}>{l}</option>)}
          </select>
          {!canManage && <span className="muted spacer">Read-only role — actions disabled</span>}
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Time</th><th>Severity</th><th>Rule</th><th>District</th><th>Device</th>
                <th>Message</th><th>Status</th><th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {(alerts || []).map((a: any) => (
                <tr key={a.id}>
                  <td className="mono">{new Date(a.created_at).toLocaleString()}</td>
                  <td><span className={"pill " + a.level}>{a.level}</span></td>
                  <td>{a.rule}</td>
                  <td>{a.district}</td>
                  <td className="mono">{a.device_id}</td>
                  <td className="muted">{a.message}</td>
                  <td><span className={"pill " + a.status}>{a.status}</span></td>
                  <td>
                    {canManage && a.status !== "resolved" ? (
                      <div className="row" style={{ gap: 6 }}>
                        {a.status === "open" && (
                          <button className="btn ghost sm" onClick={() => act(a.id, "acknowledge")}>Acknowledge</button>
                        )}
                        <button className="btn sm" onClick={() => act(a.id, "resolve")}>Resolve</button>
                      </div>
                    ) : <span className="muted">—</span>}
                  </td>
                </tr>
              ))}
              {(!alerts || alerts.length === 0) && (
                <tr><td colSpan={8} className="muted">No matching alerts.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </Shell>
  );
}
