# ClinicOps API (Milestone 2)

Synthetic IT support portal. All examples use seed users and password `ClinicOps-Seed-Only-1`.

## Auth

### `POST /auth/login`

```json
{ "username": "req.alex", "password": "ClinicOps-Seed-Only-1" }
```

Returns `access_token`, `user_id`, `role`. Send `Authorization: Bearer <token>` on protected routes.

### `GET /auth/me`

Current user profile.

## Catalog (read)

| Method | Path | Who |
|--------|------|-----|
| GET | `/applications` | any authenticated |
| GET | `/assets` | any authenticated |
| GET | `/users` | requester → self only; staff → list (optional `?role=it_staff`) |

## Tickets

| Method | Path | Who | Notes |
|--------|------|-----|-------|
| POST | `/tickets` | any authenticated | Creates as **current user** requester; status `open` |
| GET | `/tickets` | requester → own; staff → all | Query: `status`, `limit`, `offset` |
| GET | `/tickets/{id}` | owner or staff | Requester guessing another id → **403** |
| POST | `/tickets/{id}/events` | IT staff / admin | `note`, `escalation`, `resolution`, `assigned` |
| POST | `/tickets/{id}/transition` | IT staff / admin | Valid edges only |

### Create

```json
{
  "subject": "Scanner offline",
  "description": "No device after reboot",
  "application_id": 2,
  "asset_id": 5,
  "priority": "high"
}
```

### Transition

Allowed: `open→in_progress→resolved→closed`; `resolved→open` (reopen) **requires** `reason`.

```json
{ "to_status": "in_progress", "assignee_id": 9, "priority": "high" }
```

```json
{ "to_status": "open", "reason": "Issue recurred after patch" }
```

Invalid transition → **400** `Invalid transition …`.

### Events

Troubleshooting note:

```json
{ "event_type": "note", "note": "Checked power and USB cable." }
```

Escalation (local only — no outbound messages):

```json
{
  "event_type": "escalation",
  "reason": "Firmware defect suspected",
  "intended_owner": "vendor.support@example.invalid",
  "next_action": "Await callback"
}
```

Resolution:

```json
{
  "event_type": "resolution",
  "symptoms": "Hang on launch",
  "checks_performed": "Logs + reboot",
  "fix": "Cleared cache",
  "verification_result": "Launched twice successfully"
}
```

## Permission summary

- Requesters: create/list/view **own** tickets only; cannot transition or add staff events.
- IT staff / administrator: view all; assign; notes; escalation; resolution; transitions.

## Inventory import (Milestone 3)

### `POST /assets/import` (IT staff / admin)

Multipart file field `file` (UTF-8 CSV).

Required columns: `asset_tag`, `category`, `location`, `status`  
Optional: `application_id`, `notes`

Categories: `workstation`, `scanner`, `mixed_reality_headset`  
Statuses: `active`, `awaiting_review`, `retired`

**All-or-nothing:** any invalid/duplicate row → HTTP 400 with `row_errors[]`; existing inventory unchanged.

## Change requests (Milestone 3)

| Method | Path | Who |
|--------|------|-----|
| GET | `/change-requests` | staff / admin |
| POST | `/change-requests` | staff / admin (propose) |
| POST | `/change-requests/{id}/approve` | **admin only** |
| POST | `/change-requests/{id}/apply` | **admin only** (writes application fields) |
| POST | `/change-requests/{id}/verify` | **admin only** (requires `rollback_note`) |

Lifecycle: `proposed → approved → applied → verified`. Audit events include before/after.

## Reports (Milestone 3, staff / admin)

| Method | Path | SQL module |
|--------|------|------------|
| GET | `/reports/ticket-aging` | `app/reports/queries.py` `TICKET_AGING_SQL` |
| GET | `/reports/resolution-times` | `RESOLUTION_TIMES_SQL` |
| GET | `/reports/repeated-incidents` | `REPEATED_INCIDENTS_SQL` |
| GET | `/reports/inventory-awaiting-review` | `INVENTORY_AWAITING_REVIEW_SQL` |
| GET | `/reports/changes-awaiting-approval` | `CHANGES_AWAITING_APPROVAL_SQL` |
| GET | `/reports/export` | `EXPORT_TICKETS_SQL` + formula-prefix escaping |

Requesters receive **403** on all `/reports/*` routes.
