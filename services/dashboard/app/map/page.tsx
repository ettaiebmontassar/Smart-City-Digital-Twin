"use client";

import { useState } from "react";
import dynamic from "next/dynamic";
import useSWR from "swr";
import Shell from "@/components/Shell";
import { fetcher } from "@/lib/api";

const CityMap = dynamic(() => import("@/components/CityMap"), {
  ssr: false,
  loading: () => <div className="chart-empty" style={{ height: 560 }}>Loading map…</div>,
});

const LAYERS = [
  { key: "airquality", label: "Air Quality" },
  { key: "traffic", label: "Traffic" },
  { key: "energy", label: "Energy" },
  { key: "noise", label: "Noise" },
  { key: "waste", label: "Waste Fill" },
  { key: "parking", label: "Parking" },
];

export default function MapPage() {
  const [sensor, setSensor] = useState("airquality");
  const { data: points } = useSWR(`/telemetry/heatmap?sensor_type=${sensor}`, fetcher, { refreshInterval: 7000 });
  const { data: districts } = useSWR("/kpi/districts", fetcher);
  const center: [number, number] = [36.8065, 10.1815];

  return (
    <Shell
      title="Interactive City Map"
      subtitle="Geospatial sensor distribution and intensity heatmap"
    >
      <div className="card">
        <div className="toolbar">
          <span className="field-label">Layer</span>
          <select className="select" value={sensor} onChange={(e) => setSensor(e.target.value)}>
            {LAYERS.map((l) => <option key={l.key} value={l.key}>{l.label}</option>)}
          </select>
          <span className="muted spacer">{points?.length ?? 0} sensors · refreshes every 7s</span>
        </div>

        <CityMap points={points || []} sensor={sensor} center={center} />

        <div className="map-legend">
          <span className="legend-item"><span className="legend-dot" style={{ background: "rgb(60,255,60)" }} /> Low</span>
          <span className="legend-item"><span className="legend-dot" style={{ background: "rgb(255,255,60)" }} /> Moderate</span>
          <span className="legend-item"><span className="legend-dot" style={{ background: "rgb(255,60,60)" }} /> High</span>
          <span className="spacer">Districts: {(districts || []).map((d: any) => d.name).join(" · ")}</span>
        </div>
      </div>
    </Shell>
  );
}
