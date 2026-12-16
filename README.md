# ClinicOps

Fictional university dental school **IT support portal** for resume evidence (Job 15056).  
Synthetic users, devices, and tickets only. **Not** a clinical system. No HIPAA claims, no axiUm / 3Shape / Pyxis integration, no patient data.

**Supported runtime:** local Docker Compose (cloud deploy not configured).

## Stack

- Backend: Python 3.12, FastAPI, SQLModel, Alembic, PostgreSQL 16
- Frontend: React + TypeScript (Vite)
- Auth: standard-library JWT HS256 (hmac/hashlib/base64)
- Packaging: Docker Compose

## Quick start

```bash
git clone <this-repo-url>
cd <repo>
cp .env.example .env
docker compose up --build
```

| Service | URL |
|---------|-----|
| Web UI | http://localhost:5173 |
| API | http://localhost:8000 |
| OpenAPI | http://localhost:8000/docs |
| Postgres | localhost:5432 |

On API start: wait for DB → `alembic upgrade head` → seed synthetic data.  
Current migration head: **`002_m3_ops`**.

### Seed accounts (synthetic)

Password for all seed users: `ClinicOps-Seed-Only-1`

| Username | Role |
|----------|------|
| `req.alex` | requester |
| `it.jordan` | it_staff |
| `admin.sam` | administrator |

Design targets: **3 roles / 12 users / 25 assets / 100 tickets**.

```bash
docker compose exec api alembic upgrade head
docker compose exec api python -m app.seed
docker compose exec api python -m app.seed --force   # destructive reseed
docker compose exec -e PYTHONPATH=/app api pytest -q /app/tests
# Milestone 4 recorded: 32 passed
```

## Demo script (≈3 minutes)

1. UI as `req.alex` — submit a scanner/workstation ticket  
2. UI as `it.jordan` — assign, note, resolve  
3. As `req.blake` — open that ticket URL → denied (403)  
4. `POST /assets/import` with a duplicate tag → row-level errors, no corruption  
5. Staff `/reports/ticket-aging` — match one total to ticket rows  
6. Admin change approve → apply → verify; skim `docs/support-runbook.md`

## Milestones

1. Requirements, schema, seed, Compose skeleton  
2. Ticket APIs, RBAC, React UI  
3. CSV import, change workflow, SQL reports, `002_m3_ops`  
4. **This branch** — ISSUE-001 fix + regression, backup/restore log, handover docs, demo evidence  

## Docs

- [docs/requirements.md](docs/requirements.md) — scope & permission matrix  
- [docs/schema.md](docs/schema.md) — ER & migrations  
- [docs/api.md](docs/api.md) — endpoints  
- [docs/support-runbook.md](docs/support-runbook.md) — troubleshooting  
- [docs/handover.md](docs/handover.md) — ops handover  
- [docs/verification.md](docs/verification.md) — recorded commands/results  
- [docs/ai-development-notes.md](docs/ai-development-notes.md) — AI-assisted change notes  
- [docs/release-notes.md](docs/release-notes.md) — release summary  
- [docs/issues/ISSUE-001-empty-rollback-note.md](docs/issues/ISSUE-001-empty-rollback-note.md)

## Out of scope

Scheduling, billing, clinical decision support, patient portal, AI diagnosis.
