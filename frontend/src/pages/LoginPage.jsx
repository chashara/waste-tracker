import { useState } from "react";
import { login } from "../api";

export default function LoginPage() {
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const hint = import.meta.env.VITE_LOGIN_HINT;

  async function handleSubmit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await login(password);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="card login-card">
      <h1>Manager login</h1>
      <p className="muted">Log in to manage ingredients and prices and to see the dashboard.</p>
      {hint && <p className="login-hint">{hint}</p>}
      {error && <p className="banner error">{error}</p>}
      <form onSubmit={handleSubmit}>
        <label className="field">
          <span className="label">Password</span>
          <input
            className="input"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoFocus
          />
        </label>
        <div className="form-actions">
          <button type="submit" className="btn-primary" disabled={busy || !password}>
            {busy ? "Logging in..." : "Log in"}
          </button>
        </div>
      </form>
    </section>
  );
}