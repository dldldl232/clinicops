"""Regression for ISSUE-001: whitespace-only rollback_note must be rejected."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _applied_change(client: TestClient, it_staff: dict, admin: dict) -> int:
    propose = client.post(
        "/change-requests",
        headers=it_staff["headers"],
        json={
            "application_id": 4,
            "proposed_values": {"version": "issue-001-repro"},
        },
    )
    assert propose.status_code == 201, propose.text
    change_id = propose.json()["id"]
    assert (
        client.post(
            f"/change-requests/{change_id}/approve",
            headers=admin["headers"],
        ).status_code
        == 200
    )
    applied = client.post(
        f"/change-requests/{change_id}/apply",
        headers=admin["headers"],
    )
    assert applied.status_code == 200
    assert applied.json()["status"] == "applied"
    return change_id


def test_verify_rejects_whitespace_only_rollback_note(
    client: TestClient,
    it_staff: dict,
    admin: dict,
) -> None:
    change_id = _applied_change(client, it_staff, admin)
    resp = client.post(
        f"/change-requests/{change_id}/verify",
        headers=admin["headers"],
        json={"rollback_note": "   \t  "},
    )
    assert resp.status_code == 400, resp.text
    detail = resp.json()["detail"]
    assert "rollback" in str(detail).lower()

    current = client.get("/change-requests", headers=admin["headers"])
    assert current.status_code == 200
    match = next(item for item in current.json() if item["id"] == change_id)
    assert match["status"] == "applied"
    assert not (match.get("rollback_note") or "").strip()


def test_verify_accepts_real_rollback_note(
    client: TestClient,
    it_staff: dict,
    admin: dict,
) -> None:
    change_id = _applied_change(client, it_staff, admin)
    resp = client.post(
        f"/change-requests/{change_id}/verify",
        headers=admin["headers"],
        json={"rollback_note": "  Restore version from prior audit before-value.  "},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["status"] == "verified"
    assert body["rollback_note"] == "Restore version from prior audit before-value."
