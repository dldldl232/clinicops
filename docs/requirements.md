# ClinicOps Requirements (Milestone 1)

**Product:** ClinicOps — fictional university dental school IT support portal  
**Status:** Milestone 1 (requirements + schema + seed + Compose skeleton)  
**Data:** Synthetic users, assets, and tickets only. Not a clinical system.

## 1. Purpose

ClinicOps helps a fictional university dental school IT team track:

- Support tickets and escalation history
- Application configuration records
- Simulation-lab and workstation devices (assets)
- Software / configuration change requests with approval history

It demonstrates application development, database schema design, RBAC, and support workflows. It does **not** provide clinical care, patient records, scheduling, billing, or AI diagnosis.

## 2. In scope (MVP)

1. **Support tickets and escalation** — create, assign, transition (Open → In Progress → Resolved → Closed), reopen with reason, local escalation and resolution notes.
2. **Application and device records** — applications with version/support contact; assets with unique tags and categories; CSV inventory import with row-level validation (Milestone 3).
3. **Access and change history** — roles requester / IT staff / administrator; server-enforced permissions; audit log; change requests (proposed → approved → applied → verified).
4. **SQL reports and export** — ticket aging, MTTR, repeated incidents, pending reviews/approvals (Milestone 3).

## 3. Out of scope

- Appointment scheduling
- Billing or insurance
- Clinical decision-making or charting
- Patient portal
- AI diagnosis or treatment recommendations
- Claims of HIPAA compliance, axiUm / 3Shape / Pyxis integration, or proprietary dental-system expertise
- External vendor messaging (escalations are recorded locally only)

## 4. Roles

| Role | Description |
|------|-------------|
| **requester** | Faculty/staff/lab user who files and follows their own tickets |
| **it_staff** | IT operators who triage, assign, resolve tickets and run operational reports |
| **administrator** | Approves role/config changes and controlled configuration updates |

## 5. Permission matrix

| Capability | requester | it_staff | administrator |
|------------|-----------|----------|---------------|
| Create ticket (own requester) | Yes | Yes | Yes |
| View own tickets | Yes | Yes | Yes |
| View any ticket | No | Yes | Yes |
| Assign / transition tickets | No | Yes | Yes |
| Add troubleshooting / resolution notes | No | Yes | Yes |
| Record escalation (local only) | No | Yes | Yes |
| List applications / assets (read) | Yes (limited) | Yes | Yes |
| Propose configuration change | No | Yes | Yes |
| Approve / apply / verify change | No | No | Yes |
| Import asset CSV | No | Yes | Yes |
| Run restricted SQL reports / export | No | Yes | Yes |
| Change user roles | No | No | Yes |
| View audit log | No | Limited (ops) | Yes |

Enforcement is in the API (Milestone 2+), not only the UI. Changing a URL or ticket id must not bypass role checks.

## 6. User stories

### Requester

- As a requester, I can file a ticket linked to an application and/or lab device so IT knows what broke.
- As a requester, I can see status and event history for **my** tickets only.
- As a requester, I cannot open another user's ticket or restricted reports by guessing URLs.

### IT staff

- As IT staff, I can assign priority and an owner, add notes, and move tickets through valid statuses.
- As IT staff, I can reopen a resolved ticket with a required reason.
- As IT staff, I can record an escalation (reason, intended owner, next action) without sending external messages.
- As IT staff, I can capture resolution notes: symptoms, checks, fix, verification result.

### Administrator

- As an administrator, I can approve account-role and controlled configuration changes.
- As an administrator, I can see audit events for who changed what, when, with before/after fields.

## 7. Functional requirements (MVP)

| ID | Requirement | Acceptance criteria |
|----|-------------|---------------------|
| R1 | Ticket lifecycle | Valid transitions: Open → In Progress → Resolved → Closed; Resolved → Open (reopen) with reason; invalid transitions return 4xx |
| R2 | Ticket association | Ticket may reference `application_id` and/or `asset_id`; FKs enforced |
| R3 | Event history | Status changes, notes, escalations, resolution notes stored as `ticket_events` |
| R4 | Applications | Name, version, support contact, last review date, configuration notes |
| R5 | Assets | Unique `asset_tag`; category ∈ {workstation, scanner, mixed_reality_headset}; location; support status |
| R6 | RBAC | Backend rejects unauthorized reads/writes by role |
| R7 | Change requests | Status ∈ {proposed, approved, applied, verified}; rollback note recorded when verified |
| R8 | Audit | Actor, timestamp, action, entity type/id, changed fields (before/after) |
| R9 | Reports | Parameterized SQL with same access rules; CSV export escapes spreadsheet-formula prefixes (M3) |
| R10 | Inventory import | Duplicate tags / missing columns / invalid rows produce row-level errors; no silent corruption (M3) |

## 8. Non-functional requirements

- Fresh clone starts with documented Docker Compose commands and deterministic synthetic seed.
- No real PII or production credentials in seed data, logs, or screenshots.
- Schema changes go through Alembic migrations.
- Auth uses standard-library JWT primitives (HS256 via hmac/hashlib/base64); no custom crypto inventions.

## 9. Milestone 1 acceptance

- [x] `docs/requirements.md` and `docs/schema.md` present
- [x] SQLModel models for all seven tables with FKs and constraints
- [x] Alembic initial migration creates full schema
- [x] Deterministic seed: 3 roles, 12 users, 25 assets, 100 tickets (design targets)
- [x] Docker Compose: PostgreSQL + API; migrate + seed documented
- [x] FastAPI skeleton starts with `/health`
- [x] README states fictional portal + synthetic data

## 10. Milestone 2 acceptance

- [x] Ticket APIs: create/list/get, events, transitions with invalid-transition rejection
- [x] Assignment, priority, troubleshooting/resolution notes, local escalation records
- [x] Server-side RBAC (requester own tickets only, including by URL)
- [x] React + TypeScript UI for requester submit/follow and IT staff assign/note/resolve
- [x] pytest covering normal, invalid, and unauthorized paths

## 11. Milestone 3 acceptance

- [x] CSV inventory import with row-level errors; no corruption on partial failure
- [x] Change workflow proposed → approved → applied → verified (+ rollback note); admin-only approve; audit before/after
- [x] SQL reports: aging, resolution times (reopen handling), repeated incidents, awaiting review/approval, CSV export escaping
- [x] Alembic migration `002_m3_ops` preserves existing rows
- [x] pytest for import, unauthorized changes, report fixtures

## 12. Milestone 4 acceptance

- [x] Real bug writeup + failing then passing regression (ISSUE-001)
- [x] Backup/restore executed and logged in `docs/verification.md`
- [x] Support runbook, handover, verification, AI notes, release notes
- [x] Demo evidence captured under project `media/clinicops-demo/`
- [x] Local Compose documented as supported path (no Azure deploy)
