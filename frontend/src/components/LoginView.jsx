"use client";

import { useState } from "react";
import { authApi } from "@/lib/api";

const DEMO_ACCOUNTS = [
  { label: "Admin", email: "admin@moonlay.com", password: "password123" },
  { label: "Budi", email: "budi@moonlay.com", password: "password123" },
  { label: "Siti", email: "siti@moonlay.com", password: "password123" },
  { label: "Andi", email: "andi@moonlay.com", password: "password123" },
];

export default function LoginView({ onLoginSuccess }) {
  const [email, setEmail] = useState("admin@moonlay.com");
  const [password, setPassword] = useState("password123");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      const data = await authApi.login(email, password);
      onLoginSuccess(data.access_token, data.user);
    } catch (err) {
      setError(err.message || "Login gagal. Periksa email dan password.");
    } finally {
      setLoading(false);
    }
  }

  function fillDemo(account) {
    setEmail(account.email);
    setPassword(account.password);
    setError("");
  }

  return (
    <div className="login-page">
      <div className="login-card">
        <div className="brand-row">
          <div className="brand-logo">M</div>
          <span className="brand-badge">Moonlay Technologies</span>
        </div>
        <h1 className="login-title">Simple Task Management</h1>
        <p className="login-subtitle">
          Masuk untuk mengelola task tim, memantau deadline, dan bertanya ke AI
          Task Assistant.
        </p>

        {error && <div className="alert-error">{error}</div>}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label" htmlFor="email">
              Email
            </label>
            <input
              id="email"
              type="email"
              className="input"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="admin@moonlay.com"
              required
            />
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="password">
              Password
            </label>
            <input
              id="password"
              type="password"
              className="input"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              required
            />
          </div>

          <button
            type="submit"
            className="btn btn-primary"
            style={{ width: "100%" }}
            disabled={loading}
          >
            {loading ? "Memproses..." : "Masuk ke Workspace"}
          </button>
        </form>

        <div className="demo-box">
          <p className="demo-box-title">Akun Demo (Password: password123)</p>
          <div className="demo-chips">
            {DEMO_ACCOUNTS.map((acc) => (
              <button
                key={acc.email}
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => fillDemo(acc)}
              >
                {acc.label}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
