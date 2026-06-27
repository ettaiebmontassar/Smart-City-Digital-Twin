"use client";

import useSWR from "swr";
import Shell from "@/components/Shell";
import { fetcher, getUser, hasRole } from "@/lib/api";

const ROLE_LABEL: Record<string, string> = {
  super_admin: "Super Admin",
  city_operator: "City Operator",
  analyst: "Analyst",
  viewer: "Viewer",
};

export default function AdminPage() {
  const isAdmin = hasRole(getUser()?.role, "super_admin");

  const { data: stats } = useSWR(isAdmin ? "/admin/stats" : null, fetcher, { refreshInterval: 15000 });
  const { data: users } = useSWR(isAdmin ? "/admin/users" : null, fetcher);
  const { data: audit } = useSWR(isAdmin ? "/admin/audit?limit=120" : null, fetcher, { refreshInterval: 8000 });

  if (!isAdmin) {
    return (
      <Shell title="Administration" subtitle="Restricted area">
        <div className="notice err">Access denied — Super Admin role required.</div>
      </Shell>
    );
  }

  return (
    <Shell
      title="Administration"
      subtitle="User management and security audit trail"
    >
      <div className="grid cards" style={{ marginBottom: 18 }}>
        <div className="kpi">
          <div className="kpi-label">Total Users</div>
          <div className="kpi-value accent">{stats?.users_total ?? "—"}</div>
          <div className="kpi-foot">Across all roles</div>
        </div>
        <div className="kpi">
          <div className="kpi-label">Audit Events (24h)</div>
          <div className="kpi-value">{stats?.audit_24h ?? "—"}</div>
          <div className="kpi-foot">Logged actions</div>
        </div>
        <div className="kpi">
          <div className="kpi-label">Logins (24h)</div>
          <div className="kpi-value">{stats?.logins_24h ?? "—"}</div>
          <div className="kpi-foot">Successful sign-ins</div>
        </div>
        <div className="kpi">
          <div className="kpi-label">Device Commands (24h)</div>
          <div className="kpi-value">{stats?.commands_24h ?? "—"}</div>
          <div className="kpi-foot">Remote control actions</div>
        </div>
      </div>

      <div className="grid split-r">
        <div className="card">
          <div className="card-head"><span className="card-title">Users & Roles</span></div>
          <div className="table-wrap">
            <table>
              <thead><tr><th>Username</th><th>Role</th><th>Status</th></tr></thead>
              <tbody>
                {(users || []).map((u: any) => (
                  <tr key={u.id}>
                    <td>{u.username}<div className="muted">{u.email}</div></td>
                    <td>{ROLE_LABEL[u.role] || u.role}</td>
                    <td><span className={"pill " + (u.is_active ? "active" : "offline")}>{u.is_active ? "active" : "disabled"}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="card">
          <div className="card-head"><span className="card-title">Audit Log</span></div>
          <div className="table-wrap">
            <table>
              <thead><tr><th>Time</th><th>User</th><th>Role</th><th>Action</th><th>Resource</th><th>IP</th></tr></thead>
              <tbody>
                {(audit || []).map((a: any, i: number) => (
                  <tr key={i}>
                    <td className="mono">{new Date(a.time).toLocaleString()}</td>
                    <td>{a.username || "—"}</td>
                    <td className="muted">{a.role || "—"}</td>
                    <td>{a.action}</td>
                    <td className="mono">{a.resource || "—"}</td>
                    <td className="muted">{a.ip || "—"}</td>
                  </tr>
                ))}
                {(!audit || audit.length === 0) && (
                  <tr><td colSpan={6} className="muted">No audit events yet.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </Shell>
  );
}
