export type Role = "requester" | "it_staff" | "administrator";

export interface AuthUser {
  id: number;
  username: string;
  display_name: string;
  role: Role;
  active: boolean;
}

export interface TicketEvent {
  id: number;
  ticket_id: number;
  actor_id: number;
  actor_username?: string | null;
  event_type: string;
  note?: string | null;
  created_at: string;
}

export interface Ticket {
  id: number;
  subject: string;
  description: string;
  requester_id: number;
  requester_username?: string | null;
  assignee_id?: number | null;
  assignee_username?: string | null;
  application_id?: number | null;
  asset_id?: number | null;
  priority: string;
  status: string;
  created_at: string;
  resolved_at?: string | null;
  updated_at: string;
  events: TicketEvent[];
}

export interface Application {
  id: number;
  name: string;
  version: string;
  support_contact: string;
}

export interface Asset {
  id: number;
  asset_tag: string;
  category: string;
  location: string;
  status: string;
  application_id?: number | null;
}

export interface StaffUser {
  id: number;
  username: string;
  display_name: string;
  role: string;
  active: boolean;
}
