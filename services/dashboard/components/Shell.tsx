"use client";

import { useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import Link from "next/link";
import { getToken, getUser, hasRole, logout } from "@/lib/api";
import {
  IconOverview, IconMap, IconBell, IconDevices, IconAnalytics, IconShield,
  IconLogout, IconMenu, IconClose,
} from "@/components/Icons";

// Each item declares the minimum role required; the nav is filtered per user.
const NAV = [
  { href: "/", label: "Overview", Icon: IconOverview, min: "viewer", group: "Operations" },
  { href: "/map", label: "City Map", Icon: IconMap, min: "viewer", group: "Operations" },
  { href: "/alerts", label: "Alerts", Icon: IconBell, min: "viewer", group: "Operations" },
  { href: "/devices", label: "Devices", Icon: IconDevices, min: "viewer", group: "Operations" },
  { href: "/analytics", label: "AI Analytics", Icon: IconAnalytics, min: "analyst", group: "Intelligence" },
  { href: "/admin", label: "Administration", Icon: IconShield, min: "super_admin", group: "Administration" },
];

const ROLE_LABEL: Record<string, string> = {
  super_admin: "Super Admin",
  city_operator: "City Operator",
  analyst: "Analyst",
  viewer: "Viewer",
};

export default function Shell({
  children, title, subtitle, actions,
}: {
  children: React.ReactNode;
  title: string;
  subtitle?: string;
  actions?: React.ReactNode;
}) {
  const pathname = usePathname();
  const router = useRouter();
  const [user, setUser] = useState<{ username: string; role: string } | null>(null);
  const [drawer, setDrawer] = useState(false);

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    setUser(getUser());
  }, [router]);

  // Close the mobile drawer whenever the route changes.
  useEffect(() => { setDrawer(false); }, [pathname]);

  if (!user) return null;

  const items = NAV.filter((n) => hasRole(user.role, n.min));
  const groups = items.reduce((acc: Record<string, typeof items>, n) => {
    (acc[n.group] ||= []).push(n);
    return acc;
  }, {});

  return (
    <div className="layout">
      {drawer && <div className="drawer-overlay" onClick={() => setDrawer(false)} />}

      <aside className={"sidebar" + (drawer ? " open" : "")}>
        <div className="brand-logo">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/logo.png" alt="Smart City Digital Twin" />
        </div>

        {Object.entries(groups).map(([group, links]) => (
          <div key={group}>
            <div className="nav-label">{group}</div>
            <nav className="nav">
              {links.map(({ href, label, Icon }) => (
                <Link key={href} href={href} className={pathname === href ? "active" : ""}>
                  <Icon size={18} />
                  {label}
                </Link>
              ))}
            </nav>
          </div>
        ))}

        <div className="sidebar-foot">
          <div className="row" style={{ justifyContent: "space-between" }}>
            <div>
              <div className="who">{user.username}</div>
              <div className="role">{ROLE_LABEL[user.role] || user.role}</div>
            </div>
            <button className="btn ghost icon" title="Sign out" onClick={logout}>
              <IconLogout size={16} />
            </button>
          </div>
        </div>
      </aside>

      <main className="content">
        <div className="topbar">
          <button
            className="hamburger"
            aria-label={drawer ? "Close menu" : "Open menu"}
            onClick={() => setDrawer((v) => !v)}
          >
            {drawer ? <IconClose size={20} /> : <IconMenu size={20} />}
          </button>
          <span className="brand-name">Smart City</span>
          <span className="live spacer"><span className="dot" /> Live</span>
        </div>

        <div className="page-head">
          <div>
            <h1>{title}</h1>
            {subtitle && <p>{subtitle}</p>}
          </div>
          <div className="page-actions">
            <span className="live"><span className="dot" /> Live</span>
            {actions}
          </div>
        </div>
        <div className="fade-in" key={pathname}>{children}</div>
      </main>
    </div>
  );
}
