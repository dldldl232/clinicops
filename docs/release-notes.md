# ClinicOps Release Notes

## v0.4.0 / Milestone 4 (reliability + handover) — 2026-12-15 (America/Los_Angeles)

Shipped on branch `cursor/clinicops-milestone-4-1a1f`.

### Highlights

- **ISSUE-001 fixed:** change verify rejects blank/whitespace-only `rollback_note` (regression tests included)
- CSV export formula escaping also covers leading-whitespace prefixes
- Backup/restore executed and logged (`docs/verification.md`)
- Support runbook, handover, AI notes, issue writeup completed
- Recorded pytest: **32 passed**

### Prior milestones included in this tree

| Milestone | Contents |
|-----------|----------|
| 1 | Requirements, schema, Alembic `001_initial`, seed, Compose skeleton |
| 2 | Ticket APIs, RBAC, React UI |
| 3 | CSV import, change workflow, SQL reports, Alembic `002_m3_ops` |

### Not in this release

- Azure/cloud production deploy (local Compose is supported)
- Automatic config rollback endpoint
- Outbound vendor messaging for escalations
