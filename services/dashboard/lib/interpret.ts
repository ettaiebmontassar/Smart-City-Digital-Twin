// Turns raw sensor values into plain-language status a citizen can understand.

export type Tone = "good" | "ok" | "warn" | "bad" | "crit";

// Tuned for contrast on a light background.
export const TONE_COLOR: Record<Tone, string> = {
  good: "#16a34a",
  ok: "#0d9488",
  warn: "#d97706",
  bad: "#ea580c",
  crit: "#dc2626",
};

export interface Status {
  label: string;
  tone: Tone;
  desc: string;
}

export function airQuality(aqi?: number): Status {
  const v = aqi ?? 0;
  if (v <= 50) return { label: "Good", tone: "good", desc: "Air is clean and healthy to breathe." };
  if (v <= 100) return { label: "Moderate", tone: "ok", desc: "Air quality is acceptable." };
  if (v <= 150) return { label: "Unhealthy for Sensitive", tone: "warn", desc: "Sensitive people should limit time outdoors." };
  if (v <= 200) return { label: "Unhealthy", tone: "bad", desc: "Everyone should reduce outdoor effort." };
  return { label: "Hazardous", tone: "crit", desc: "Avoid outdoor activity if possible." };
}

export function traffic(pct?: number): Status {
  const v = pct ?? 0;
  if (v < 30) return { label: "Flowing", tone: "good", desc: "Roads are clear across the city." };
  if (v < 60) return { label: "Moderate", tone: "ok", desc: "Some traffic — expect minor delays." };
  if (v < 85) return { label: "Busy", tone: "warn", desc: "Heavy traffic — allow extra time." };
  return { label: "Congested", tone: "bad", desc: "Severe congestion — consider alternatives." };
}

export function noise(db?: number): Status {
  const v = db ?? 0;
  if (v < 50) return { label: "Quiet", tone: "good", desc: "Calm, peaceful noise levels." };
  if (v < 70) return { label: "Normal", tone: "ok", desc: "Typical city background noise." };
  if (v < 85) return { label: "Noisy", tone: "warn", desc: "Noticeably loud in places." };
  return { label: "Very Loud", tone: "bad", desc: "Noise may be disruptive." };
}

// rate = average "occupied" (0..1) across parking sensors
export function parking(rate?: number): Status {
  const r = rate ?? 0;
  const free = Math.max(0, Math.round((1 - r) * 100));
  if (r < 0.7) return { label: "Spaces Available", tone: "good", desc: `About ${free}% of bays are free.` };
  if (r < 0.9) return { label: "Filling Up", tone: "warn", desc: `Around ${free}% of bays still free.` };
  return { label: "Nearly Full", tone: "bad", desc: `Only ${free}% of bays free — park elsewhere.` };
}

export function energy(kw?: number): Status {
  const v = kw ?? 0;
  if (v < 6) return { label: "Low Demand", tone: "good", desc: "Power use is light right now." };
  if (v < 12) return { label: "Normal", tone: "ok", desc: "Typical electricity demand." };
  return { label: "High Demand", tone: "warn", desc: "Heavy electricity demand on the grid." };
}

export function pickAvg(metrics: any[] | undefined, sensor: string): number | undefined {
  const m = (metrics || []).find((x) => x.sensor_type === sensor);
  return m ? Number(m.avg_value) : undefined;
}
