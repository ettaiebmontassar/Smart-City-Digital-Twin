"use client";

import "leaflet/dist/leaflet.css";
import { MapContainer, TileLayer, CircleMarker, Tooltip } from "react-leaflet";

// Expected value ranges per sensor type, used to map value → colour.
const RANGES: Record<string, [number, number]> = {
  airquality: [0, 300],
  traffic: [0, 100],
  energy: [0, 50],
  noise: [30, 110],
  water: [0, 60],
  waste: [0, 100],
  parking: [0, 1],
  lighting: [0, 160],
  weather: [0, 40],
};

function colorFor(sensor: string, value: number): string {
  const [lo, hi] = RANGES[sensor] || [0, 100];
  const t = Math.max(0, Math.min(1, (value - lo) / (hi - lo || 1)));
  // green → yellow → red
  const r = Math.round(255 * Math.min(1, t * 2));
  const g = Math.round(255 * Math.min(1, (1 - t) * 2));
  return `rgb(${r},${g},60)`;
}

export default function CityMap({
  points,
  sensor,
  center,
}: {
  points: any[];
  sensor: string;
  center: [number, number];
}) {
  return (
    <MapContainer center={center} zoom={12} style={{ height: 560, width: "100%", borderRadius: 14 }} preferCanvas>
      <TileLayer
        attribution='&copy; OpenStreetMap &copy; CARTO'
        url="https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png"
      />
      {points
        .filter((p) => p.lat && p.lon && p.value != null)
        .map((p) => (
          <CircleMarker
            key={p.device_id}
            center={[p.lat, p.lon]}
            radius={5}
            pathOptions={{
              color: colorFor(sensor, Number(p.value)),
              fillColor: colorFor(sensor, Number(p.value)),
              fillOpacity: 0.7,
              weight: 1,
            }}
          >
            <Tooltip>
              <b>{p.device_id}</b>
              <br />
              {p.district} · {sensor}
              <br />
              value: {p.value}
            </Tooltip>
          </CircleMarker>
        ))}
    </MapContainer>
  );
}
