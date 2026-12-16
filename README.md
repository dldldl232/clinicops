# ClinicOps

Fictional university dental school **IT support portal** for resume evidence (Job 15056).  
Synthetic users, devices, and tickets only. **Not** a clinical system. No HIPAA claims, no axiUm / 3Shape / Pyxis integration, no patient data.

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

Services:

| Service | URL |
|---------|-----|
| Web UI | http://localhost:5173 |
| API | http://localhost:8000 |
| OpenAPI | http://localhost:8000/docs |
| Postgres | localhost:5432 |

On API start: wait for DB → `alembic upgrade head` → seed synthetic data.

### Seed accounts (synthetic)

Password for all seed users: `ClinicOps-Seed-Only-1`

| Username | Role |
|----------|------|
| `req.alex` | requester |
| `it.jordan` | it_staff |
| `admin.sam` | administrator |

Design targets: **3 roles / 12 users / 25 assets / 100 tickets**.

### Manual migrate / seed

```bash
docker compose exec api alembic upgrade head
docker compose exec api python -m app.seed
docker compose exec api python -m app.seed --force   # destructive reseed
```

### Tests (recorded against Compose API + Postgres)

```bash
docker compose exec -e PYTHONPATH=/app api pytest -q /app/tests
```

## UI how-to (Milestone 2)

1. Open http://localhost:5173 and sign in as `req.alex`.
2. **New ticket** — pick application/asset, submit.
3. Sign out; sign in as `it.jordan`.
4. Open the ticket → assign/priority → transition Open → In Progress → Resolved → Closed.
5. Add troubleshooting notes, local escalation, and resolution notes.
6. As `req.blake`, opening another requester’s ticket URL is denied by the API (403).

## Milestone status

1. **Done** — requirements, schema, migration, seed, Compose skeleton  
2. **Done** — ticket APIs, RBAC, React UI, pytest  
3. **This branch** — CSV import, change workflow, SQL reports, migration `002_m3_ops`  
4. Reliability, runbooks, demo  

### Milestone 3 highlights

- `POST /assets/import` — all-or-nothing CSV with row-level errors
- Change requests: propose → approve → apply → verify (admin approve/apply/verify)
- Reports under `/reports/*` (staff/admin); SQL in `app/reports/queries.py`
- Export escapes spreadsheet formula prefixes (`=`, `+`, `-`, `@`, …)  

## Docs

- [docs/requirements.md](docs/requirements.md)
- [docs/schema.md](docs/schema.md)
- [docs/api.md](docs/api.md)

## Out of scope

Scheduling, billing, clinical decision support, patient portal, AI diagnosis.
