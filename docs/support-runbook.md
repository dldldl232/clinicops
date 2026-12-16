# ClinicOps Support Runbook

Fictional university dental school IT portal — **synthetic data only**. Not a clinical system.

## Quick reference

| Symptom | First check |
|---------|-------------|
| UI cannot reach API | `curl http://localhost:8000/health`; Compose `api` logs |
| Login fails | Seed password `ClinicOps-Seed-Only-1`; user `active` |
| Import failed | Response `row_errors` / `missing_columns`; no silent writes |
| Access denied (403) | Role vs permission matrix; wrong ticket URL |
| Change stuck | Status must be proposed→approved→applied→verified |
| Reports empty | Date range; staff token; seed/demo data present |

## 1. Connection / startup failure

**Symptoms:** browser cannot load UI or API returns connection errors.

```bash
docker compose ps
docker compose logs db --tail 50
docker compose logs api --tail 50
curl -s http://localhost:8000/health
```

**Common causes**

- Postgres not healthy → wait for healthcheck; `docker compose restart db`
- API waiting forever / bridge networking → ensure containers share Compose network; on some VMs `net.bridge.bridge-nf-call-iptables=0` was required for ICC
- Port conflict on 5432/8000/5173 → stop conflicting processes or change published ports

**Recovery:** `docker compose up --build -d` then re-check `/health`.

## 2. Failed inventory CSV import

**Symptoms:** `POST /assets/import` returns 400; UI shows errors.

**Do**

1. Read `missing_columns` and each `row_errors[].errors`.
2. Confirm required headers: `asset_tag,category,location,status`.
3. Fix duplicates (file or DB), invalid category/status, bad `application_id`.
4. Re-upload. Import is **all-or-nothing** — a failed run does **not** partially insert rows.

**Rollback:** none required for a failed import (no writes). If a **successful** bad import landed, retire tags via SQL only in a maintained window (no soft-delete API in MVP) or restore from backup (see `docs/verification.md`).

## 3. Denied access (401 / 403)

| Code | Meaning | Action |
|------|---------|--------|
| 401 | Missing/invalid token | Re-login; check `Authorization: Bearer` |
| 403 | Authenticated but not allowed | Requester opening another user’s ticket or `/reports/*`; IT trying to **approve** a change |

Permission matrix: `docs/requirements.md`.  
Escalation: only **administrator** approves/applies/verifies configuration changes.

## 4. Failed change checks

**Symptoms:** cannot approve/apply/verify; or verified without usable rollback note.

1. Confirm status ladder: `proposed → approved → applied → verified`.
2. Approve/apply/verify require **admin** token.
3. Verify requires non-blank `rollback_note` after trim (**ISSUE-001** fixed).
4. Inspect audit: query `audit_events` for `change.propose|approve|apply|verify`.

**Rollback of an applied config:** use the recorded `rollback_note` and audit `changed_fields.before` to manually restore application fields (MVP has no automatic rollback endpoint). Prefer restoring DB from `pg_dump` if many rows affected.

## 5. Ticket transition rejected

Invalid path (e.g. `open → closed`) returns 400 `Invalid transition …`.  
Reopen (`resolved → open`) requires `reason`.  
Only IT staff / admin may transition.

## 6. Escalation (local only)

Escalation events are **recorded in ClinicOps only**. MVP sends **no** external vendor messages. If a user expected email/Slack outbound, clarify that limitation (`docs/handover.md`).

## 7. When to restore from backup

- Accidental bulk data loss
- Bad successful import that cannot be cleaned quickly
- Failed migration experiment (use additive migrations; restore if needed)

Commands: see executed procedure in `docs/verification.md`.
