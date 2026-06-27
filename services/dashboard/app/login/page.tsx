"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { login } from "@/lib/api";
import { IconEye, IconEyeOff } from "@/components/Icons";

const DEMO = [
  { user: "admin", role: "Super Admin" },
  { user: "operator", role: "Operator" },
  { user: "analyst", role: "Analyst" },
  { user: "viewer", role: "Viewer" },
];

export default function LoginPage() {
  const router = useRouter();
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("admin123");
  const [show, setShow] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  function fillDemo(user: string) {
    setUsername(user);
    setPassword(user + "123");
    setError("");
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await login(username, password);
      router.replace("/");
    } catch (err: any) {
      setError(err.message || "Login failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="login-wrap">
      <form className="card login-card" onSubmit={submit}>
        <div className="login-accent" />
        <div className="login-logo">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/logo.png" alt="Smart City Digital Twin" />
        </div>
        <div className="brand-sub" style={{ textAlign: "center", padding: "0 0 22px" }}>
          Operations Console
        </div>

        {error && <div className="error">{error}</div>}

        <label className="field-label">Username</label>
        <input
          className="input"
          placeholder="Enter username"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          autoComplete="username"
        />
        <label className="field-label">Password</label>
        <div className="input-group">
          <input
            className="input"
            type={show ? "text" : "password"}
            placeholder="Enter password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="current-password"
          />
          <button
            type="button"
            className="input-addon"
            aria-label={show ? "Hide password" : "Show password"}
            onClick={() => setShow((v) => !v)}
          >
            {show ? <IconEyeOff size={17} /> : <IconEye size={17} />}
          </button>
        </div>

        <button className="btn" style={{ width: "100%", justifyContent: "center", marginTop: 4 }} disabled={busy}>
          {busy ? "Signing in…" : "Sign in"}
        </button>

        <div className="demo-block">
          <div className="demo-label">Quick sign-in — demo accounts</div>
          <div className="demo-grid">
            {DEMO.map((d) => (
              <button
                type="button"
                key={d.user}
                className={"demo-chip" + (username === d.user ? " active" : "")}
                onClick={() => fillDemo(d.user)}
              >
                <span className="demo-user">{d.user}</span>
                <span className="demo-role">{d.role}</span>
              </button>
            ))}
          </div>
        </div>
      </form>
    </div>
  );
}
