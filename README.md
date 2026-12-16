# ClinicOps

Fictional university dental school **IT support portal** for resume evidence (Job 15056).  
Synthetic users, devices, and tickets only. **Not** a clinical system. No HIPAA claims, no axiUm / 3Shape / Pyxis integration, no patient data.

Milestone 1 delivers requirements, schema, Alembic migration, deterministic seed, Docker Compose, and a FastAPI skeleton with health + auth scaffolding. Ticket workflow APIs and React UI arrive in Milestone 2.

## Stack

- Python 3.12, FastAPI, SQLModel
- PostgreSQL 16, Alembic
- Docker Compose
- JWT auth scaffolding via standard-library HMAC-SHA256 (no custom crypto)

## Quick start

```bash
git clone <this-repo-url>
cd <repo>
cp .env.example .env
docker compose up --build
```

On first start the API container:

1. Waits for PostgreSQL
2. Runs `alembic upgrade head`
3. Seeds synthetic data (`python -m app.seed`)
4. Serves the API on [http://localhost:8000](http://localhost:8000)

Health check:

```bash
curl -s http://localhost:8000/health
```

Interactive docs: [http://localhost:8000/docs](http://localhost:8000/docs)

### Manual migrate / seed (inside API container)

```bash
docker compose exec api alembic upgrade head
docker compose exec api python -m app.seed
# destructive reseed:
docker compose exec api python -m app.seed --force
```

### Local (without Compose API)

Requires a reachable Postgres matching `DATABASE_URL` in `.env`:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload
```

## Seed design targets

| Entity | Count |
|--------|------:|
| Roles | 3 (`requester`, `it_staff`, `administrator`) |
| Users | 12 |
| Assets | 25 |
| Tickets | 100 |

All seed users share the synthetic password `ClinicOps-Seed-Only-1` (documented for local demo only). Example usernames: `req.alex`, `it.jordan`, `admin.sam`.

Login scaffolding:

```bash
curl -s -X POST http://localhost:8000/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"admin.sam","password":"ClinicOps-Seed-Only-1"}'
```

## Documentation

- [docs/requirements.md](docs/requirements.md) — scope, stories, permission matrix, acceptance
- [docs/schema.md](docs/schema.md) — ER, constraints, enums, migration notes

## Milestone map

1. **This PR** — requirements + schema + seed + Compose skeleton
2. Ticket APIs + React UI
3. Inventory import, change workflow, SQL reports
4. Reliability, runbooks, demo

## Out of scope

Scheduling, billing, clinical decision support, patient portal, AI diagnosis.
