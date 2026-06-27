"use client";

import useSWR from "swr";
import {
  Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis, CartesianGrid,
} from "recharts";
import Shell from "@/components/Shell";
import { IconCheck } from "@/components/Icons";
import { fetcher } from "@/lib/api";
import {
  airQuality, traffic, noise, parking, energy, pickAvg, TONE_COLOR, Status,
} from "@/lib/interpret";

function Skeleton({ className }: { className?: string }) {
  return <span className={"skeleton " + (className || "")} />;
}

function Glance({ name, status, reading, loading }:
  { name: string; status: Status; reading?: React.ReactNode; loading?: boolean }) {
  const color = TONE_COLOR[status.tone];
  if (loading) {
    return (
      <div className="glance-card" style={{ ["--tone" as any]: "var(--border-strong)" }}>
        <div className="glance-top">
          <span className="glance-name">{name}</span>
        </div>
        <Skeleton className="sk-value" />
        <div style={{ marginTop: 10 }}><Skeleton className="sk-line" /></div>
        <div style={{ marginTop: 8, width: "60%" }}><Skeleton className="sk-line" /></div>
      </div>
    );
  }
  return (
    <div className="glance-card" style={{ ["--tone" as any]: color }}>
      <div className="glance-top">
        <span className="glance-name">{name}</span>
        <span className="tone-badge" style={{ ["--tone" as any]: color, background: color }} />
      </div>
      <div className="glance-status" style={{ color }}>{status.label}</div>
      <div className="glance-desc">{status.desc}</div>
      {reading && <div className="glance-reading">{reading}</div>}
    </div>
  );
}

function HeroStat({ value, label, dot, loading }:
  { value: React.ReactNode; label: string; dot?: string; loading?: boolean }) {
  return (
    <div className="hero-stat">
      <div className="v">{loading ? <Skeleton className="sk-value" /> : (value ?? "—")}</div>
      <div className="l">{dot && <span className="kpi-dot" style={{ background: dot }} />}{label}</div>
    </div>
  );
}

const fmtTime = (t: string) => new Date(t).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

function TrendCard({ title, hint, sensor, unit, color }:
  { title: string; hint: string; sensor: string; unit: string; color: string }) {
  const { data } = useSWR(`/telemetry/series?sensor_type=${sensor}&hours=6&bucket=5m`, fetcher, { refreshInterval: 8000 });
  const rows = (data || []).map((r: any) => ({ t: fmtTime(r.time), v: Number(r.value) }));
  return (
    <div className="card interactive">
      <div className="card-head">
        <span className="card-title">{title}</span>
        <span className="muted">{hint}</span>
      </div>
      {rows.length === 0 ? <div className="chart-empty">Collecting data…</div> : (
        <ResponsiveContainer width="100%" height={190}>
          <LineChart data={rows} margin={{ top: 4, right: 6, bottom: 0, left: -16 }}>
            <CartesianGrid stroke="#e4e9f2" strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="t" stroke="#6c7a93" fontSize={11} tickLine={false} axisLine={false} minTickGap={30} />
            <YAxis stroke="#6c7a93" fontSize={11} tickLine={false} axisLine={false} width={42} />
            <Tooltip contentStyle={{ background: "#ffffff", border: "1px solid #d2dae8", borderRadius: 8, fontSize: 12, boxShadow: "0 4px 14px rgba(16,24,40,.08)" }} labelStyle={{ color: "#6c7a93" }} />
            <Line type="monotone" dataKey="v" stroke={color} strokeWidth={2} dot={false} isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
      )}
      <div className="muted" style={{ marginTop: 6 }}>{unit}</div>
    </div>
  );
}

export default function Overview() {
  const { data: kpi } = useSWR("/kpi/overview", fetcher, { refreshInterval: 5000 });
  const { data: alerts } = useSWR("/alerts?limit=6", fetcher, { refreshInterval: 5000 });

  const loadingKpi = !kpi;
  const m = kpi?.metrics;
  const aqi = pickAvg(m, "airquality");
  const cong = pickAvg(m, "traffic");
  const park = pickAvg(m, "parking");
  const nz = pickAvg(m, "noise");
  const en = pickAvg(m, "energy");
  const onlinePct = kpi?.devices_total ? Math.round((kpi.devices_online / kpi.devices_total) * 100) : null;

  return (
    <Shell title="My City Today" subtitle="A simple, live view of how the city is doing right now">
      <div className="hero">
        <div className="hero-eyebrow">City Operations · Live</div>
        <div className="hero-title">Everything you need to know, at a glance</div>
        <div className="hero-stats">
          <HeroStat loading={loadingKpi} value={kpi?.devices_total?.toLocaleString()} label="Connected sensors" />
          <HeroStat loading={loadingKpi} value={onlinePct != null ? onlinePct + "%" : null} dot="#34d399" label="Online now" />
          <HeroStat loading={loadingKpi} value={kpi?.msgs_per_min?.toLocaleString()} label="Updates / min" />
          <HeroStat loading={loadingKpi} value={kpi?.alerts_open} dot="#fbbf24"
            label={`Active issues · ${kpi?.alerts_critical ?? 0} urgent`} />
        </div>
      </div>

      <div className="section-heading">City at a Glance <span className="hint">— what these mean for you</span></div>
      <div className="grid glance" style={{ marginBottom: 22 }}>
        <Glance name="Air Quality" loading={loadingKpi} status={airQuality(aqi)}
          reading={<>Air Quality Index: <b>{aqi != null ? Math.round(aqi) : "—"}</b> <span className="muted">(lower is better)</span></>} />
        <Glance name="Traffic" loading={loadingKpi} status={traffic(cong)}
          reading={<>Average congestion: <b>{cong != null ? Math.round(cong) + "%" : "—"}</b></>} />
        <Glance name="Parking" loading={loadingKpi} status={parking(park)}
          reading={<>Citywide occupancy: <b>{park != null ? Math.round(park * 100) + "%" : "—"}</b></>} />
        <Glance name="Noise Level" loading={loadingKpi} status={noise(nz)}
          reading={<>Average: <b>{nz != null ? Math.round(nz) + " dB" : "—"}</b></>} />
        <Glance name="Energy Use" loading={loadingKpi} status={energy(en)}
          reading={<>Average draw: <b>{en != null ? en.toFixed(1) + " kW" : "—"}</b></>} />
      </div>

      <div className="section-heading">Trends (last 6 hours)</div>
      <div className="grid cols-3" style={{ marginBottom: 22 }}>
        <TrendCard title="Air Quality" hint="lower is better" sensor="airquality" unit="Air Quality Index (AQI)" color="#0d9488" />
        <TrendCard title="Traffic" hint="lower is better" sensor="traffic" unit="Road congestion (%)" color="#ea580c" />
        <TrendCard title="Energy Demand" hint="city total" sensor="energy" unit="Average power per meter (kW)" color="#7c3aed" />
      </div>

      <div className="card">
        <div className="card-head">
          <span className="card-title">What&apos;s Happening Now</span>
          <span className="muted">latest incidents detected automatically</span>
        </div>
        <div className="table-wrap">
          <table>
            <thead><tr><th>Time</th><th>Severity</th><th>What</th><th>Where</th></tr></thead>
            <tbody>
              {(alerts || []).map((a: any) => (
                <tr key={a.id}>
                  <td className="mono">{fmtTime(a.created_at)}</td>
                  <td><span className={"pill " + a.level}>{a.level}</span></td>
                  <td>{a.message}</td>
                  <td>{a.district}</td>
                </tr>
              ))}
              {(!alerts || alerts.length === 0) && (
                <tr><td colSpan={4}>
                  <div className="empty-state">
                    <span className="em-emoji"><IconCheck size={20} /></span>
                    <span className="em-title">All clear</span>
                    <span className="em-sub">No incidents detected right now.</span>
                  </div>
                </td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </Shell>
  );
}
