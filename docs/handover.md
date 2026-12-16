# ClinicOps Handover

## What this is

ClinicOps is a **fictional** university dental school IT support portal built as resume evidence for an application-development / support role. It tracks synthetic tickets, assets, applications, and configuration changes. It is **not** a clinical, billing, or patient system and does **not** claim HIPAA or vendor (axiUm / 3Shape / Pyxis) expertise.

## Setup (supported path)

```bash
git clone <repo>
cd <repo>
cp .env.example .env
docker compose up --build
```

| Service | URL |
|---------|-----|
| Web UI | http://localhost:5173 |
| API / OpenAPI | http://localhost:8000 /docs |
| Postgres | localhost:5432 |

Seed password (all synthetic users): `ClinicOps-Seed-Only-1`  
Examples: `req.alex`, `it.jordan`, `admin.sam`

**Cloud deploy:** not configured. Local Compose is the supported runtime for this MVP.

## Routine maintenance

| Task | Command / note |
|------|----------------|
| Migrate | `docker compose exec api alembic upgrade head` (current head: `002_m3_ops`) |
| Reseed (destructive) | `docker compose exec api python -m app.seed --force` |
| Tests | `docker compose exec -e PYTHONPATH=/app api pytest -q /app/tests` |
| Backup | `pg_dump -Fc` via Compose — see `docs/verification.md` |
| Logs | `docker compose logs -f api` |

## Architecture map

- `app/tickets/` — ticket RBAC + transitions  
- `app/inventory/` — CSV import  
- `app/changes/` — config change workflow  
- `app/reports/queries.py` — parameterized SQL reports  
- `frontend/` — React + TypeScript Vite UI  
- `alembic/versions/` — `001_initial`, `002_m3_ops`

## Known limitations

- No automatic config rollback API (rollback note + audit before-values only)
- Escalations are local records only (no outbound messaging)
- Requesters cannot run reports
- No Azure/production hardening, rate limits, or SSO
- Seed/demo DB accumulates extra rows when tests run against the live Compose database

## Cross-training checklist

- [ ] Fresh `docker compose up --build` succeeds; `/health` ok  
- [ ] Login as requester; create ticket; follow status  
- [ ] Login as IT staff; assign, note, transition, resolve  
- [ ] Second requester denied on first requester’s ticket URL  
- [ ] CSV import with duplicate tag shows row errors; DB unchanged  
- [ ] Admin approve → apply → verify change; audit row present  
- [ ] Staff open `/reports/ticket-aging` and `/reports/export`  
- [ ] Read `docs/support-runbook.md` and `docs/issues/ISSUE-001-empty-rollback-note.md`  
- [ ] Practice `pg_dump` / `pg_restore` from `docs/verification.md`  

## Contacts

Synthetic support labels only (e.g. `it-apps@clinicops.example`) — no real people or credentials.
