"""Configuration change workflow and authorization tests."""

from __future__ import annotations

from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.db import engine
from app.models import Application, AuditEvent


def test_full_change_lifecycle_with_audit(
    client: TestClient,
    it_staff: dict,
    admin: dict,
) -> None:
    propose = client.post(
        "/change-requests",
        headers=it_staff["headers"],
        json={
            "application_id": 1,
            "proposed_values": {
                "version": "9.9.9-m3",
                "configuration_notes": "Milestone 3 test change",
            },
        },
    )
    assert propose.status_code == 201, propose.text
    change_id = propose.json()["id"]
    assert propose.json()["status"] == "proposed"

    denied = client.post(
        f"/change-requests/{change_id}/approve",
        headers=it_staff["headers"],
    )
    assert denied.status_code == 403

    approved = client.post(
        f"/change-requests/{change_id}/approve",
        headers=admin["headers"],
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"
    assert approved.json()["approver_id"] == admin["user_id"]

    applied = client.post(
        f"/change-requests/{change_id}/apply",
        headers=admin["headers"],
    )
    assert applied.status_code == 200
    assert applied.json()["status"] == "applied"
    assert applied.json()["applied_at"] is not None

    with Session(engine) as session:
        app = session.get(Application, 1)
        assert app is not None
        assert app.version == "9.9.9-m3"
        assert app.configuration_notes == "Milestone 3 test change"

    verified = client.post(
        f"/change-requests/{change_id}/verify",
        headers=admin["headers"],
        json={"rollback_note": "Restore prior version from backup note (synthetic)."},
    )
    assert verified.status_code == 200
    body = verified.json()
    assert body["status"] == "verified"
    assert "Restore prior" in body["rollback_note"]
    assert body["verified_at"] is not None

    with Session(engine) as session:
        audits = session.exec(
            select(AuditEvent).where(
                AuditEvent.entity_type == "change_requests",
                AuditEvent.entity_id == change_id,
            )
        ).all()
        actions = {a.action for a in audits}
        assert "change.propose" in actions
        assert "change.approve" in actions
        assert "change.verify" in actions
        apply_app = session.exec(
            select(AuditEvent).where(
                AuditEvent.entity_type == "applications",
                AuditEvent.action == "change.apply",
            )
        ).all()
        assert apply_app
        assert apply_app[-1].changed_fields is not None
        assert "before" in apply_app[-1].changed_fields
        assert "after" in apply_app[-1].changed_fields


def test_requester_cannot_propose_or_approve(
    client: TestClient,
    requester_a: dict,
) -> None:
    propose = client.post(
        "/change-requests",
        headers=requester_a["headers"],
        json={"application_id": 1, "proposed_values": {"version": "0.0.0"}},
    )
    assert propose.status_code == 403

    listing = client.get("/change-requests", headers=requester_a["headers"])
    assert listing.status_code == 403
