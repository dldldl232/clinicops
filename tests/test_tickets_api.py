"""Milestone 2 ticket API tests: normal, invalid, and unauthorized paths."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import create_open_ticket


def test_requester_creates_and_lists_own_tickets(
    client: TestClient,
    requester_a: dict,
) -> None:
    created = create_open_ticket(client, requester_a["headers"], subject="Alex scanner issue")
    assert created["status"] == "open"
    assert created["requester_id"] == requester_a["user_id"]
    assert created["events"]
    assert created["events"][0]["event_type"] == "created"

    listing = client.get("/tickets", headers=requester_a["headers"])
    assert listing.status_code == 200
    ids = {item["id"] for item in listing.json()["items"]}
    assert created["id"] in ids


def test_requester_cannot_view_other_requester_ticket_by_url(
    client: TestClient,
    requester_a: dict,
    requester_b: dict,
) -> None:
    created = create_open_ticket(client, requester_a["headers"], subject="Private to Alex")
    denied = client.get(f"/tickets/{created['id']}", headers=requester_b["headers"])
    assert denied.status_code == 403
    assert "Not allowed" in denied.json()["detail"]


def test_it_staff_can_view_any_ticket(
    client: TestClient,
    requester_a: dict,
    it_staff: dict,
) -> None:
    created = create_open_ticket(client, requester_a["headers"], subject="Staff visible")
    ok = client.get(f"/tickets/{created['id']}", headers=it_staff["headers"])
    assert ok.status_code == 200
    assert ok.json()["id"] == created["id"]


def test_valid_transition_path_and_resolution_note(
    client: TestClient,
    requester_a: dict,
    it_staff: dict,
) -> None:
    ticket = create_open_ticket(client, requester_a["headers"], subject="Full lifecycle")
    tid = ticket["id"]
    headers = it_staff["headers"]

    assigned = client.post(
        f"/tickets/{tid}/events",
        headers=headers,
        json={
            "event_type": "assigned",
            "assignee_id": it_staff["user_id"],
            "priority": "high",
        },
    )
    assert assigned.status_code == 200
    assert assigned.json()["assignee_id"] == it_staff["user_id"]
    assert assigned.json()["priority"] == "high"

    to_progress = client.post(
        f"/tickets/{tid}/transition",
        headers=headers,
        json={"to_status": "in_progress"},
    )
    assert to_progress.status_code == 200
    assert to_progress.json()["status"] == "in_progress"

    note = client.post(
        f"/tickets/{tid}/events",
        headers=headers,
        json={"event_type": "note", "note": "Checked cables and restarted service."},
    )
    assert note.status_code == 200

    to_resolved = client.post(
        f"/tickets/{tid}/transition",
        headers=headers,
        json={"to_status": "resolved"},
    )
    assert to_resolved.status_code == 200
    assert to_resolved.json()["status"] == "resolved"
    assert to_resolved.json()["resolved_at"] is not None

    resolution = client.post(
        f"/tickets/{tid}/events",
        headers=headers,
        json={
            "event_type": "resolution",
            "symptoms": "App hung on launch",
            "checks_performed": "Logs + reboot",
            "fix": "Cleared cache",
            "verification_result": "Launch succeeded twice",
        },
    )
    assert resolution.status_code == 200
    assert "Verification result" in (resolution.json()["events"][-1]["note"] or "")

    closed = client.post(
        f"/tickets/{tid}/transition",
        headers=headers,
        json={"to_status": "closed"},
    )
    assert closed.status_code == 200
    assert closed.json()["status"] == "closed"


def test_reopen_requires_reason_and_clears_resolved_at(
    client: TestClient,
    requester_a: dict,
    it_staff: dict,
) -> None:
    ticket = create_open_ticket(client, requester_a["headers"], subject="Reopen case")
    tid = ticket["id"]
    headers = it_staff["headers"]
    for to_status in ("in_progress", "resolved"):
        resp = client.post(
            f"/tickets/{tid}/transition",
            headers=headers,
            json={"to_status": to_status},
        )
        assert resp.status_code == 200, resp.text

    missing = client.post(
        f"/tickets/{tid}/transition",
        headers=headers,
        json={"to_status": "open"},
    )
    assert missing.status_code == 400
    assert "reason" in missing.json()["detail"].lower()

    reopened = client.post(
        f"/tickets/{tid}/transition",
        headers=headers,
        json={"to_status": "open", "reason": "Issue recurred after update"},
    )
    assert reopened.status_code == 200
    body = reopened.json()
    assert body["status"] == "open"
    assert body["resolved_at"] is None
    assert any(e["event_type"] == "reopen" for e in body["events"])


def test_invalid_transition_rejected(
    client: TestClient,
    requester_a: dict,
    it_staff: dict,
) -> None:
    ticket = create_open_ticket(client, requester_a["headers"], subject="Bad transition")
    resp = client.post(
        f"/tickets/{ticket['id']}/transition",
        headers=it_staff["headers"],
        json={"to_status": "closed"},
    )
    assert resp.status_code == 400
    assert "Invalid transition" in resp.json()["detail"]


def test_requester_cannot_transition_or_add_staff_events(
    client: TestClient,
    requester_a: dict,
) -> None:
    ticket = create_open_ticket(client, requester_a["headers"], subject="Requester blocked")
    tid = ticket["id"]
    headers = requester_a["headers"]

    transition = client.post(
        f"/tickets/{tid}/transition",
        headers=headers,
        json={"to_status": "in_progress"},
    )
    assert transition.status_code == 403

    note = client.post(
        f"/tickets/{tid}/events",
        headers=headers,
        json={"event_type": "note", "note": "Should fail"},
    )
    assert note.status_code == 403


def test_escalation_is_local_only_record(
    client: TestClient,
    requester_a: dict,
    it_staff: dict,
) -> None:
    ticket = create_open_ticket(client, requester_a["headers"], subject="Escalation")
    resp = client.post(
        f"/tickets/{ticket['id']}/events",
        headers=it_staff["headers"],
        json={
            "event_type": "escalation",
            "reason": "Vendor firmware bug suspected",
            "intended_owner": "vendor.support@example.invalid",
            "next_action": "Wait for callback; no outbound message in MVP",
        },
    )
    assert resp.status_code == 200
    note = resp.json()["events"][-1]["note"] or ""
    assert "no external message" in note.lower()
    assert "Vendor firmware" in note


def test_unauthenticated_ticket_access_denied(client: TestClient) -> None:
    assert client.get("/tickets").status_code == 401
    assert client.get("/tickets/1").status_code == 401
    assert client.post("/tickets", json={"subject": "x", "description": "y"}).status_code == 401


def test_missing_ticket_returns_404(client: TestClient, it_staff: dict) -> None:
    resp = client.get("/tickets/999999", headers=it_staff["headers"])
    assert resp.status_code == 404


def test_transition_assignment_note_uses_real_assignee_id(
    client: TestClient,
    requester_a: dict,
    it_staff: dict,
) -> None:
    ticket = create_open_ticket(client, requester_a["headers"], subject="Assignee note check")
    resp = client.post(
        f"/tickets/{ticket['id']}/transition",
        headers=it_staff["headers"],
        json={
            "to_status": "in_progress",
            "assignee_id": it_staff["user_id"],
            "priority": "medium",
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["assignee_id"] == it_staff["user_id"]
    assigned_notes = [
        e["note"] for e in body["events"] if e["event_type"] == "assigned" and e["note"]
    ]
    assert assigned_notes
    assert f"user_id={it_staff['user_id']}" in assigned_notes[-1]
    assert "user_id=0" not in assigned_notes[-1]
