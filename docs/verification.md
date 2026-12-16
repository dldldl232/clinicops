# ClinicOps Verification Log

**Environment:** Docker Compose on local agent VM  
**Branch:** `cursor/clinicops-milestone-4-1a1f`  
**Timezone for this log:** America/Los_Angeles (machine clock UTC)

All counts and command outputs below were **recorded from actual runs**, not estimates.

## 1. Stack health

```bash
docker compose up --build -d
curl -s http://localhost:8000/health
# {"status":"ok","service":"clinicops-api","version":"0.4.0"}
docker compose exec api alembic current
# 002_m3_ops (head)
```

## 2. Automated tests (Milestone 4)

**Failing reproduction for ISSUE-001 (before fix):**

```text
1 failed, 1 passed  — test_verify_rejects_whitespace_only_rollback_note
AssertionError: assert 200 == 400
```

**Full suite after fix (recorded):**

```bash
docker compose exec -e PYTHONPATH=/app api pytest -q /app/tests
```

```text
32 passed, 1 warning in 1.58s
```

## 3. Backup / restore (executed)

Pre-dump counts on database `clinicops`:

```text
users=12
assets=29
tickets=155
```

(Assets/tickets above seed targets because M2–M4 API tests created additional synthetic rows.)

Commands run:

```bash
docker compose exec -T db pg_dump -U clinicops -d clinicops -Fc -f /tmp/clinicops.dump
docker compose cp db:/tmp/clinicops.dump ./backups/clinicops-m4.dump
# dump size recorded: 41173 bytes

docker compose exec -T db psql -U clinicops -d postgres -c "DROP DATABASE IF EXISTS clinicops_restore;"
docker compose exec -T db psql -U clinicops -d postgres -c "CREATE DATABASE clinicops_restore OWNER clinicops;"
docker compose exec -T db pg_restore -U clinicops -d clinicops_restore --clean --if-exists /tmp/clinicops.dump
```

Post-restore counts on `clinicops_restore`:

```text
users=12
assets=29
tickets=155
alembic=002_m3_ops
```

Primary database `clinicops` remained intact (`primary_users=12`).  
**Outcome:** restore matched dump counts; Alembic revision preserved.

## 4. RBAC spot checks

- Requester `req.blake` → `GET /tickets/{other_id}` → **403** (verified in M2 UI smoke + API tests)
- Requester → `/reports/*` → **403** (pytest)
- IT staff → change approve → **403**; admin → **200** (pytest)

## 5. CSV import spot check

Invalid/duplicate rows return HTTP 400 with `row_errors` and `imported_count=0`; existing inventory unchanged (pytest `test_inventory_import.py`).

## 6. Deploy note

**Supported path:** local Docker Compose only for this resume MVP.  
Azure / cloud deploy was **not** attempted (not straightforward in this environment; no App Service/AKS credentials wired). See `docs/handover.md`.
