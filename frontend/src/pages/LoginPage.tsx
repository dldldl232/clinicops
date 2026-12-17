import { useState, type FormEvent } from "react";
import { Navigate } from "react-router-dom";

import { ApiError } from "../api";
import { useAuth } from "../auth";

export function LoginPage() {
  const { login, user, loading } = useAuth();
  const [username, setUsername] = useState("req.alex");
  const [password, setPassword] = useState("ClinicOps-Seed-Only-1");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  if (!loading && user) {
    return <Navigate to="/" replace />;
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      await login(username, password);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Login failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="login-wrap">
      <div className="login-stage">
        <section className="login-hero" aria-label="ClinicOps brand">
          <div className="login-hero-inner">
            <p className="login-kicker">Campus IT support</p>
            <h1>ClinicOps</h1>
            <p className="lede">
              Track lab devices, applications, and support tickets for a fictional university dental
              school — synthetic data only.
            </p>
          </div>
        </section>

        <section className="login-form-plane">
          <form onSubmit={onSubmit}>
            <div>
              <h2>Sign in</h2>
              <p className="muted">Use a synthetic seed account to continue.</p>
            </div>
            <label>
              Username
              <input
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                autoComplete="username"
              />
            </label>
            <label>
              Password
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete="current-password"
              />
            </label>
            {error ? <div className="error">{error}</div> : null}
            <button className="btn" type="submit" disabled={submitting}>
              {submitting ? "Signing in…" : "Sign in"}
            </button>
            <p className="muted">
              Try <code>req.alex</code>, <code>it.jordan</code>, or <code>admin.sam</code>.
            </p>
          </form>
        </section>
      </div>
    </div>
  );
}
