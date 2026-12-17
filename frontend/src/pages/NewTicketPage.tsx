import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";

import * as api from "../api";
import { useAuth } from "../auth";
import type { Application, Asset } from "../types";

export function NewTicketPage() {
  const { token } = useAuth();
  const navigate = useNavigate();
  const [apps, setApps] = useState<Application[]>([]);
  const [assets, setAssets] = useState<Asset[]>([]);
  const [subject, setSubject] = useState("");
  const [description, setDescription] = useState("");
  const [applicationId, setApplicationId] = useState("");
  const [assetId, setAssetId] = useState("");
  const [priority, setPriority] = useState("medium");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!token) return;
    void Promise.all([api.listApplications(token), api.listAssets(token)]).then(
      ([applicationList, assetList]) => {
        setApps(applicationList);
        setAssets(assetList);
      },
    );
  }, [token]);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (!token) return;
    setSubmitting(true);
    setError(null);
    try {
      const ticket = await api.createTicket(token, {
        subject,
        description,
        application_id: applicationId ? Number(applicationId) : null,
        asset_id: assetId ? Number(assetId) : null,
        priority,
      });
      navigate(`/tickets/${ticket.id}`);
    } catch (err) {
      setError(err instanceof api.ApiError ? err.message : "Could not create ticket");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="stack">
      <div className="section-head">
        <div>
          <h2>Submit a ticket</h2>
          <p className="muted">Link an application or lab device when you know it.</p>
        </div>
        <Link className="btn secondary" to="/">
          Back
        </Link>
      </div>
      <form className="panel stack" onSubmit={onSubmit}>
        <label>
          Subject
          <input value={subject} onChange={(e) => setSubject(e.target.value)} required />
        </label>
        <label>
          Description
          <textarea value={description} onChange={(e) => setDescription(e.target.value)} required />
        </label>
        <label>
          Application
          <select value={applicationId} onChange={(e) => setApplicationId(e.target.value)}>
            <option value="">None</option>
            {apps.map((app) => (
              <option key={app.id} value={app.id}>
                {app.name} ({app.version})
              </option>
            ))}
          </select>
        </label>
        <label>
          Device / asset
          <select value={assetId} onChange={(e) => setAssetId(e.target.value)}>
            <option value="">None</option>
            {assets.map((asset) => (
              <option key={asset.id} value={asset.id}>
                {asset.asset_tag} — {asset.category} @ {asset.location}
              </option>
            ))}
          </select>
        </label>
        <label>
          Priority
          <select value={priority} onChange={(e) => setPriority(e.target.value)}>
            <option value="low">low</option>
            <option value="medium">medium</option>
            <option value="high">high</option>
            <option value="critical">critical</option>
          </select>
        </label>
        {error ? <div className="error">{error}</div> : null}
        <button className="btn" type="submit" disabled={submitting}>
          {submitting ? "Submitting…" : "Submit ticket"}
        </button>
      </form>
    </div>
  );
}
