"use client";

export const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("sc_token");
}

export function getUser(): { username: string; role: string } | null {
  if (typeof window === "undefined") return null;
  const raw = localStorage.getItem("sc_user");
  return raw ? JSON.parse(raw) : null;
}

export function logout() {
  localStorage.removeItem("sc_token");
  localStorage.removeItem("sc_user");
  window.location.href = "/login";
}

export async function api<T = any>(path: string, opts: RequestInit = {}): Promise<T> {
  const token = getToken();
  const res = await fetch(`${API_URL}${path}`, {
    ...opts,
    headers: {
      ...(opts.headers || {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  });
  if (res.status === 401) {
    logout();
    throw new Error("Unauthorized");
  }
  if (!res.ok) throw new Error(`API ${res.status}: ${await res.text()}`);
  return res.json();
}

export const fetcher = (path: string) => api(path);

export async function login(username: string, password: string) {
  const body = new URLSearchParams({ username, password });
  const res = await fetch(`${API_URL}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body,
  });
  if (!res.ok) throw new Error("Invalid username or password");
  const data = await res.json();
  localStorage.setItem("sc_token", data.access_token);
  localStorage.setItem(
    "sc_user",
    JSON.stringify({ username: data.username, role: data.role })
  );
  return data;
}

// Role helpers (mirrors the API hierarchy).
const ROLE_LEVEL: Record<string, number> = {
  viewer: 1,
  analyst: 2,
  city_operator: 3,
  super_admin: 4,
};
export function hasRole(role: string | undefined, min: string): boolean {
  return (ROLE_LEVEL[role || ""] || 0) >= (ROLE_LEVEL[min] || 99);
}
