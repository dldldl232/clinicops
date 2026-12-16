import { useEffect, useMemo, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";

import * as api from "../api";
import { useAuth } from "../auth";
import type { StaffUser, Ticket } from "../types";

const NEXT_STATUS: Record<string, string[]> = {
  open: ["in_progress"],
  in_progress: ["resolved"],
  resolved: ["closed", "open"],
  closed: [],
};

export function TicketDetailPage() {
  const { ticketId } = useParams();
  const id = Number(ticketId);
  const { token, isStaff } = useAuth();
  const [ticket, setTicket] = useState<Ticket | null>(null);
  const [staff, setStaff] = useState<StaffUser[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [note, setNote] = useState("");
  const [toStatus, setToStatus] = useState("");
  const [reason, setReason] = useState("");
  const [assigneeId, setAssigneeId] = useState("");
  const [priority, setPriority] = useState("");
  const [escalation, setEscalation] = useState({
    reason: "",
    intended_owner: "",
    next_action: "",
  });
  const [resolution, setResolution] = useState({
    symptoms: "",
    checks_performed: "",
    fix: "",
    verification_result: "",
  });
  const [busy, setBusy] = useState(false);

  async function reload() {
    if (!token || !Number.isFinite(id)) return;
    const data = await api.getTicket(token, id);
    setTicket(data);
    setPriority(data.priority);
    setAssigneeId(data.assignee_id ? String(data.assignee_id) : "");
    const next = NEXT_STATUS[data.status] ?? [];
    setToStatus(next[0] ?? "");
  }

  useEffect(() => {
    let cancelled = false;
    async function load() {
      if (!token || !Number.isFinite(id)) return;
      try {
        const data = await api.getTicket(token, id);
        if (!cancelled) {
          setTicket(data);
          setPriority(data.priority);
          setAssigneeId(data.assignee_id ? String(data.assignee_id) : "");
          const next = NEXT_STATUS[data.status] ?? [];
          setToStatus(next[0] ?? "");
        }
        if (isStaff) {
          const people = await api.listStaff(token);
          if (!cancelled) setStaff(people);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof api.ApiError ? err.message : "Failed to load ticket");
        }
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, [token, id, isStaff]);

  const nextStatuses = useMemo(
    () => (ticket ? NEXT_STATUS[ticket.status] ?? [] : []),
    [ticket],
  );

  async function run(action: () => Promise<void>) {
    if (!token) return;
    setBusy(true);
    setError(null);
    try {
      await action();
      await reload();
    } catch (err) {
      setError(err instanceof api.ApiError ? err.message : "Action failed");
    } finally {
      setBusy(false);
    }
  }

  async function onTransition(event: FormEvent) {
    event.preventDefault();
    await run(async () => {
      await api.transitionTicket(token!, id, {
        to_status: toStatus,
        reason: reason || undefined,
        assignee_id: assigneeId ? Number(assigneeId) : null,
        priority: priority || null,
      });
      setReason("");
    });
  }

  async function onNote(event: FormEvent) {
    event.preventDefault();
    await run(async () => {
      await api.addTicketEvent(token!, id, { event_type: "note", note });
      setNote("");
    });
  }

  async function onEscalation(event: FormEvent) {
    event.preventDefault();
    await run(async () => {
      await api.addTicketEvent(token!, id, {
        event_type: "escalation",
        ...escalation,
      });
      setEscalation({ reason: "", intended_owner: "", next_action: "" });
    });
  }

  async function onResolution(event: FormEvent) {
    event.preventDefault();
    await run(async () => {
      await api.addTicketEvent(token!, id, {
        event_type: "resolution",
        ...resolution,
      });
      setResolution({
        symptoms: "",
        checks_performed: "",
        fix: "",
        verification_result: "",
      });
    });
  }

  if (!Number.isFinite(id)) {
    return <div className="error">Invalid ticket id</div>;
  }

  return (
    <div className="stack">
      <div className="row" style={{ justifyContent: "space-between" }}>
        <div>
          <h2>Ticket #{id}</h2>
          <p className="muted">
            {ticket?.subject ?? (error ? "Unavailable" : "Loading…")}
          </p>
        </div>
        <Link className="btn secondary" to="/">
          Back to list
        </Link>
      </div>

      {error ? <div className="error">{error}</div> : null}

      {ticket ? (
        <>
          <div className="panel stack">
            <div className="row">
              <span className={`badge ${ticket.status}`}>{ticket.status}</span>
              <span className="badge">{ticket.priority}</span>
              <span className="muted">
                Requester: {ticket.requester_username ?? ticket.requester_id}
              </span>
              <span className="muted">
                Assignee: {ticket.assignee_username ?? ticket.assignee_id ?? "unassigned"}
              </span>
            </div>
            <p>{ticket.description}</p>
          </div>

          <div className="panel stack">
            <h3>Event history</h3>
            {ticket.events.map((event) => (
              <div className="event" key={event.id}>
                <strong>
                  {event.event_type} · {event.actor_username ?? event.actor_id}
                </strong>
                <div className="muted">{new Date(event.created_at).toLocaleString()}</div>
                {event.note ? <pre>{event.note}</pre> : null}
              </div>
            ))}
          </div>

          {isStaff ? (
            <div className="stack">
              <form className="panel stack" onSubmit={onTransition}>
                <h3>Transition / assign</h3>
                <label>
                  Next status
                  <select value={toStatus} onChange={(e) => setToStatus(e.target.value)} required>
                    {nextStatuses.map((status) => (
                      <option key={status} value={status}>
                        {status}
                        {status === "open" ? " (reopen)" : ""}
                      </option>
                    ))}
                  </select>
                </label>
                {toStatus === "open" && ticket.status === "resolved" ? (
                  <label>
                    Reopen reason
                    <input value={reason} onChange={(e) => setReason(e.target.value)} required />
                  </label>
                ) : (
                  <label>
                    Optional note / reason
                    <input value={reason} onChange={(e) => setReason(e.target.value)} />
                  </label>
                )}
                <label>
                  Assignee
                  <select value={assigneeId} onChange={(e) => setAssigneeId(e.target.value)}>
                    <option value="">Keep current</option>
                    {staff.map((person) => (
                      <option key={person.id} value={person.id}>
                        {person.display_name} ({person.username})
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
                <button className="btn" type="submit" disabled={busy || nextStatuses.length === 0}>
                  Apply transition
                </button>
              </form>

              <form className="panel stack" onSubmit={onNote}>
                <h3>Troubleshooting note</h3>
                <label>
                  Note
                  <textarea value={note} onChange={(e) => setNote(e.target.value)} required />
                </label>
                <button className="btn secondary" type="submit" disabled={busy}>
                  Add note
                </button>
              </form>

              <form className="panel stack" onSubmit={onEscalation}>
                <h3>Escalation (local record only)</h3>
                <p className="muted">MVP records escalation locally — no external messages are sent.</p>
                <label>
                  Reason
                  <input
                    value={escalation.reason}
                    onChange={(e) => setEscalation({ ...escalation, reason: e.target.value })}
                    required
                  />
                </label>
                <label>
                  Intended owner
                  <input
                    value={escalation.intended_owner}
                    onChange={(e) =>
                      setEscalation({ ...escalation, intended_owner: e.target.value })
                    }
                  />
                </label>
                <label>
                  Next action
                  <input
                    value={escalation.next_action}
                    onChange={(e) => setEscalation({ ...escalation, next_action: e.target.value })}
                  />
                </label>
                <button className="btn secondary" type="submit" disabled={busy}>
                  Record escalation
                </button>
              </form>

              <form className="panel stack" onSubmit={onResolution}>
                <h3>Resolution notes</h3>
                <label>
                  Symptoms
                  <textarea
                    value={resolution.symptoms}
                    onChange={(e) => setResolution({ ...resolution, symptoms: e.target.value })}
                    required
                  />
                </label>
                <label>
                  Checks performed
                  <textarea
                    value={resolution.checks_performed}
                    onChange={(e) =>
                      setResolution({ ...resolution, checks_performed: e.target.value })
                    }
                    required
                  />
                </label>
                <label>
                  Fix
                  <textarea
                    value={resolution.fix}
                    onChange={(e) => setResolution({ ...resolution, fix: e.target.value })}
                    required
                  />
                </label>
                <label>
                  Verification result
                  <textarea
                    value={resolution.verification_result}
                    onChange={(e) =>
                      setResolution({ ...resolution, verification_result: e.target.value })
                    }
                    required
                  />
                </label>
                <button className="btn" type="submit" disabled={busy}>
                  Save resolution notes
                </button>
              </form>
            </div>
          ) : (
            <p className="muted">Requesters can follow status and history; IT staff handle transitions.</p>
          )}
        </>
      ) : null}
    </div>
  );
}
