import type { ReactNode } from "react";
import { Link, Navigate, Route, Routes } from "react-router-dom";

import { useAuth } from "./auth";
import { LoginPage } from "./pages/LoginPage";
import { NewTicketPage } from "./pages/NewTicketPage";
import { TicketDetailPage } from "./pages/TicketDetailPage";
import { TicketListPage } from "./pages/TicketListPage";

function Protected({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="app-shell muted anim-rise">
        Restoring ClinicOps session…
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

function Shell({ children }: { children: ReactNode }) {
  const { user, logout, isStaff } = useAuth();
  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <Link to="/" className="brand-mark" style={{ textDecoration: "none" }}>
            ClinicOps
          </Link>
          <span className="meta">
            {user?.display_name} · {user?.role}
            {isStaff ? " · staff console" : " · requester view"}
          </span>
        </div>
        <button className="btn secondary" type="button" onClick={logout}>
          Sign out
        </button>
      </header>
      <div className="anim-rise-delay">{children}</div>
    </div>
  );
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        path="/"
        element={
          <Protected>
            <Shell>
              <TicketListPage />
            </Shell>
          </Protected>
        }
      />
      <Route
        path="/tickets/new"
        element={
          <Protected>
            <Shell>
              <NewTicketPage />
            </Shell>
          </Protected>
        }
      />
      <Route
        path="/tickets/:ticketId"
        element={
          <Protected>
            <Shell>
              <TicketDetailPage />
            </Shell>
          </Protected>
        }
      />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
