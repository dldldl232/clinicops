# ClinicOps Schema (Milestone 1)

PostgreSQL schema for the fictional ClinicOps IT support portal. All data is synthetic.

## Entity relationship overview

```text
users ──────────────┐
  │                 │
  │ requester_id    │ assignee_id / actor_id / proposer_id / approver_id
  ▼                 ▼
tickets ◄──────── ticket_events
  │
  ├── application_id ──► applications ◄── change_requests
  └── asset_id ────────► assets ── application_id ──► applications

audit_events ── actor_id ──► users
```

## Tables

### users

| Column | Type | Null | Notes |
|--------|------|------|-------|
| id | INTEGER PK | no | Surrogate key |
| username | VARCHAR(64) | no | Unique login handle (synthetic) |
| display_name | VARCHAR(120) | no | Display label |
| role | VARCHAR(32) | no | Enum: `requester`, `it_staff`, `administrator` |
| active | BOOLEAN | no | Default `true` |
| password_hash | VARCHAR(128) | no | PBKDF2-SHA256 hash of synthetic seed password |
| created_at | TIMESTAMPTZ | no | Default `now()` |

**Constraints:** `UNIQUE(username)`; `CHECK (role IN (...))`.

### applications

| Column | Type | Null | Notes |
|--------|------|------|-------|
| id | INTEGER PK | no | |
| name | VARCHAR(120) | no | |
| version | VARCHAR(64) | no | |
| support_contact | VARCHAR(120) | no | Synthetic contact label |
| last_reviewed_at | DATE | yes | |
| configuration_notes | TEXT | yes | |
| created_at | TIMESTAMPTZ | no | Default `now()` |

**Constraints:** `UNIQUE(name)`.

### assets

| Column | Type | Null | Notes |
|--------|------|------|-------|
| id | INTEGER PK | no | |
| asset_tag | VARCHAR(64) | no | **Unique** inventory tag |
| category | VARCHAR(32) | no | `workstation`, `scanner`, `mixed_reality_headset` |
| location | VARCHAR(120) | no | Lab / room label |
| application_id | INTEGER FK → applications.id | yes | Optional linked app |
| status | VARCHAR(32) | no | `active`, `awaiting_review`, `retired` |
| created_at | TIMESTAMPTZ | no | Default `now()` |

**Constraints:** `UNIQUE(asset_tag)`; category/status CHECKs; FK `ON DELETE SET NULL`.

### tickets

| Column | Type | Null | Notes |
|--------|------|------|-------|
| id | INTEGER PK | no | |
| subject | VARCHAR(200) | no | Short summary |
| description | TEXT | no | |
| requester_id | INTEGER FK → users.id | no | |
| assignee_id | INTEGER FK → users.id | yes | |
| application_id | INTEGER FK → applications.id | yes | |
| asset_id | INTEGER FK → assets.id | yes | |
| priority | VARCHAR(16) | no | `low`, `medium`, `high`, `critical` |
| status | VARCHAR(32) | no | `open`, `in_progress`, `resolved`, `closed` |
| created_at | TIMESTAMPTZ | no | Default `now()` |
| resolved_at | TIMESTAMPTZ | yes | Set when first resolved; cleared on reopen |
| updated_at | TIMESTAMPTZ | no | Default `now()` |

**Constraints:** priority/status CHECKs; FKs to users/applications/assets.

**Valid status transitions (enforced in API, Milestone 2):**

- `open` → `in_progress`
- `in_progress` → `resolved`
- `resolved` → `closed`
- `resolved` → `open` (reopen; requires reason event)
- Invalid transitions rejected with 4xx

### ticket_events

| Column | Type | Null | Notes |
|--------|------|------|-------|
| id | INTEGER PK | no | |
| ticket_id | INTEGER FK → tickets.id | no | `ON DELETE CASCADE` |
| actor_id | INTEGER FK → users.id | no | |
| event_type | VARCHAR(32) | no | See enum below |
| note | TEXT | yes | |
| created_at | TIMESTAMPTZ | no | Default `now()` |

**event_type values:** `created`, `assigned`, `status_change`, `note`, `escalation`, `resolution`, `reopen`.

### change_requests

| Column | Type | Null | Notes |
|--------|------|------|-------|
| id | INTEGER PK | no | |
| application_id | INTEGER FK → applications.id | no | |
| proposer_id | INTEGER FK → users.id | no | |
| approver_id | INTEGER FK → users.id | yes | Set on approve |
| status | VARCHAR(32) | no | `proposed`, `approved`, `applied`, `verified` |
| proposed_values | JSONB | no | Proposed field map |
| rollback_note | TEXT | yes | Required conceptually when verified |
| created_at | TIMESTAMPTZ | no | Default `now()` |
| updated_at | TIMESTAMPTZ | no | Default `now()` |

### audit_events

| Column | Type | Null | Notes |
|--------|------|------|-------|
| id | INTEGER PK | no | |
| actor_id | INTEGER FK → users.id | yes | Null if system |
| action | VARCHAR(64) | no | e.g. `ticket.transition`, `change.approve` |
| entity_type | VARCHAR(64) | no | Table / domain name |
| entity_id | INTEGER | no | Affected row id |
| changed_fields | JSONB | yes | Before/after map |
| created_at | TIMESTAMPTZ | no | Default `now()` (column name in DB; brief “timestamp”) |

Application-managed audit log — not claimed tamper-proof or immutable.

## Enums (summary)

| Domain | Values |
|--------|--------|
| UserRole | requester, it_staff, administrator |
| AssetCategory | workstation, scanner, mixed_reality_headset |
| AssetStatus | active, awaiting_review, retired |
| TicketPriority | low, medium, high, critical |
| TicketStatus | open, in_progress, resolved, closed |
| TicketEventType | created, assigned, status_change, note, escalation, resolution, reopen |
| ChangeRequestStatus | proposed, approved, applied, verified |

## Indexes

- `assets.asset_tag` unique index
- `users.username` unique index
- `tickets (status, created_at)` for aging reports
- `tickets (application_id)`, `tickets (asset_id)`
- `ticket_events (ticket_id, created_at)`
- `audit_events (entity_type, entity_id)`
- `audit_events (created_at)`

## Migration notes

1. **Initial migration** (`alembic/versions/001_initial_schema.py`) creates all tables, CHECKs, FKs, and indexes in one revision.
2. **Milestone 3** (`alembic/versions/002_m3_operations.py`, revision `002_m3_ops`): adds nullable `assets.notes`, `change_requests.applied_at`, `change_requests.verified_at`, plus status indexes. **Preserves all existing rows** (additive only).
3. Apply with `alembic upgrade head` against PostgreSQL (Compose `db` service or `DATABASE_URL`).
4. Seed is **idempotent by design for empty DB**: `python -m app.seed` truncates nothing on skip; use `--force` to wipe and reseed.
5. Future migrations must preserve existing rows; never rewrite seed as a migration.
6. Enum-like columns are stored as `VARCHAR` + `CHECK` so Alembic diffs stay portable.

## Seed design targets

| Entity | Count |
|--------|------:|
| Distinct roles | 3 |
| Users | 12 |
| Assets (devices) | 25 |
| Tickets | 100 |

Also seeds a small set of applications, ticket events, change requests, and audit events so FKs and workflows have examples. Deterministic RNG seed (`clinicops-m1`) ensures reproducible rows.
