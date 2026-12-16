# ISSUE-001: Change verify accepts whitespace-only rollback_note

**Status:** Fixed in Milestone 4  
**Severity:** Medium (breaks audit/handover guarantee that verified changes record a rollback note)  
**Component:** `POST /change-requests/{id}/verify`  
**Discovered:** 2026-12-15 (America/Los_Angeles) during Milestone 4 reliability pass

## Summary

The verify step requires `rollback_note` with Pydantic `min_length=1`, but the handler stores `body.rollback_note.strip()`. A payload of spaces (`"   "`) passes validation, then becomes an empty string after strip, leaving a **verified** change with no usable rollback note.

## Reproduction

1. Start stack: `docker compose up --build`
2. As IT staff, propose a change; as admin, approve and apply it.
3. Call verify with whitespace only:

```bash
curl -s -X POST http://localhost:8000/change-requests/<id>/verify \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"rollback_note":"   "}'
```

4. **Observed (before fix):** HTTP 200, `"status":"verified"`, `"rollback_note":""`  
5. **Expected:** HTTP 400 rejecting empty rollback note after trim

## Regression test

`tests/test_issue_001_rollback_note.py` — asserts whitespace-only verify returns 400 and leaves status `applied`.

## Fix

Validate the stripped note in the verify handler (and optionally via a Pydantic field validator). Reject when empty after strip.

## Verification

```bash
docker compose exec -e PYTHONPATH=/app api pytest -q /app/tests/test_issue_001_rollback_note.py /app/tests
```
