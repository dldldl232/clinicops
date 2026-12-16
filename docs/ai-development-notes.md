# AI Development Notes

ClinicOps was built with AI-assisted coding in Cursor cloud agents. Notes below are **reviewed** changes, corrections, and how each was verified — not a claim of unsupervised correctness.

## Workflow used

1. Authoritative brief in project store → implement milestone scope only  
2. Prefer failing tests / live `curl` before calling a fix done  
3. Record actual pytest counts in `docs/verification.md`  
4. Avoid resume claims (HIPAA, vendor products, inflated metrics)

## Reviewed AI-assisted changes

### 1. Milestone 1 schema + seed

- **Assisted:** SQLModel models, Alembic `001_initial`, deterministic seed targets  
- **Human/agent review:** unique `asset_tag`, CHECKs for enums, no real PII in seed  
- **Verified:** Compose migrate + seed counts 3/12/25/100; `/health`

### 2. Milestone 2 ticket RBAC

- **Assisted:** transition matrix, event payloads, React UI  
- **Correction:** assignment event note briefly showed `user_id=0` when reading FK attribute too early — fixed to use explicit assignee id; UI 403 state no longer stuck on “Loading…”  
- **Verified:** API tests + browser smoke (`media/clinicops-m2-ui-smoke/`)

### 3. Milestone 3 import / reports

- **Assisted:** all-or-nothing CSV import; SQL in `app/reports/queries.py`  
- **Correction:** seed exit code failed API startup when live DB ticket counts drifted above design targets after tests — skip path now returns 0  
- **Correction:** import success test used fixed tags and became flaky after first green run — switched to UUID suffixes  
- **Verified:** pytest including empty report ranges and reopen MTTR fixture

### 4. Milestone 4 ISSUE-001

- **Found via live repro:** `rollback_note: "   "` verified with empty note  
- **Assisted fix + regression:** strip-then-reject in verify handler; `tests/test_issue_001_rollback_note.py`  
- **Also hardened:** CSV formula escape for leading whitespace before `=`/`+`/`-`/`@`  
- **Verified:** failing test recorded before fix; **32 passed** after fix (`docs/verification.md`)

## What AI should not decide alone

- Resume wording / compliance claims  
- Whether a migration is safe to rewrite history  
- Production secret values  
- Expanding scope into clinical features
