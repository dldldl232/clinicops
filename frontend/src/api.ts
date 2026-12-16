import type { Application, Asset, AuthUser, StaffUser, Ticket } from "./types";

const API_BASE = import.meta.env.VITE_API_BASE ?? "/api";

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null,
): Promise<T> {
  const headers = new Headers(options.headers);
  if (!headers.has("Content-Type") && options.body) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  const response = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = await response.json();
      detail = body.detail ?? detail;
      if (Array.isArray(detail)) {
        detail = detail.map((d: { msg?: string }) => d.msg ?? JSON.stringify(d)).join("; ");
      }
    } catch {
      /* ignore */
    }
    throw new ApiError(response.status, String(detail));
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return response.json() as Promise<T>;
}

export function login(username: string, password: string) {
  return request<{
    access_token: string;
    username: string;
    role: string;
    user_id: number;
    display_name: string;
  }>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ username, password }),
  });
}

export function fetchMe(token: string) {
  return request<AuthUser>("/auth/me", {}, token);
}

export function listTickets(token: string) {
  return request<{ items: Ticket[]; total: number }>("/tickets", {}, token);
}

export function getTicket(token: string, id: number) {
  return request<Ticket>(`/tickets/${id}`, {}, token);
}

export function createTicket(
  token: string,
  payload: {
    subject: string;
    description: string;
    application_id?: number | null;
    asset_id?: number | null;
    priority: string;
  },
) {
  return request<Ticket>(
    "/tickets",
    { method: "POST", body: JSON.stringify(payload) },
    token,
  );
}

export function transitionTicket(
  token: string,
  id: number,
  payload: {
    to_status: string;
    reason?: string;
    assignee_id?: number | null;
    priority?: string | null;
  },
) {
  return request<Ticket>(
    `/tickets/${id}/transition`,
    { method: "POST", body: JSON.stringify(payload) },
    token,
  );
}

export function addTicketEvent(token: string, id: number, payload: Record<string, unknown>) {
  return request<Ticket>(
    `/tickets/${id}/events`,
    { method: "POST", body: JSON.stringify(payload) },
    token,
  );
}

export function listApplications(token: string) {
  return request<Application[]>("/applications", {}, token);
}

export function listAssets(token: string) {
  return request<Asset[]>("/assets", {}, token);
}

export function listStaff(token: string) {
  return request<StaffUser[]>("/users?role=it_staff", {}, token);
}
