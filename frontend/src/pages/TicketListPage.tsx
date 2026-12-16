import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import * as api from "../api";
import { useAuth } from "../auth";
import type { Ticket } from "../types";

export function TicketListPage() {
  const { token, isStaff } = useAuth();
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      if (!token) return;
      setLoading(true);
      try {
        const result = await api.listTickets(token);
        if (!cancelled) {
          setTickets(result.items);
          setTotal(result.total);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof api.ApiError ? err.message : "Failed to load tickets");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, [token]);

  return (
    <div className="stack">
      <div className="row" style={{ justifyContent: "space-between" }}>
        <div>
          <h2>{isStaff ? "All tickets" : "My tickets"}</h2>
          <p className="muted">{total} ticket{total === 1 ? "" : "s"}</p>
        </div>
        <Link className="btn" to="/tickets/new">
          New ticket
        </Link>
      </div>
      <div className="panel">
        {error ? <div className="error">{error}</div> : null}
        {loading ? <p className="muted">Loading…</p> : null}
        {!loading && tickets.length === 0 ? <p className="muted">No tickets yet.</p> : null}
        {tickets.length > 0 ? (
          <table className="table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Subject</th>
                <th>Requester</th>
                <th>Priority</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {tickets.map((ticket) => (
                <tr key={ticket.id}>
                  <td>
                    <Link to={`/tickets/${ticket.id}`}>#{ticket.id}</Link>
                  </td>
                  <td>
                    <Link to={`/tickets/${ticket.id}`}>{ticket.subject}</Link>
                  </td>
                  <td>{ticket.requester_username ?? ticket.requester_id}</td>
                  <td>{ticket.priority}</td>
                  <td>
                    <span className={`badge ${ticket.status}`}>{ticket.status}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : null}
      </div>
    </div>
  );
}
