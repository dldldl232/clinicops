"""SQL report and CSV export tests (fixtures include empty ranges + reopens)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlmodel import Session

from app.db import engine
from app.models import Ticket, TicketEvent
from app.models.enums import TicketEventType, TicketPriority, TicketStatus
from app.reports.csv_escape import escape_cell, rows_to_csv
from tests.conftest import create_open_ticket


def test_escape_formula_prefixes() -> None:
    assert escape_cell("=1+1") == "'=1+1"
    assert escape_cell("+cmd") == "'+cmd"
    assert escape_cell("-1") == "'-1"
    assert escape_cell("@sum") == "'@sum"
    assert escape_cell(" =1+1") == "' =1+1"
    assert escape_cell("normal") == "normal"
    csv_text = rows_to_csv(["subject"], [["=HYPERLINK(x)"]])
    assert "'=HYPERLINK(x)" in csv_text


def test_requester_denied_reports(client: TestClient, requester_a: dict) -> None:
    for path in (
        "/reports/ticket-aging",
        "/reports/resolution-times",
        "/reports/repeated-incidents",
        "/reports/inventory-awaiting-review",
        "/reports/changes-awaiting-approval",
        "/reports/export",
    ):
        assert client.get(path, headers=requester_a["headers"]).status_code == 403


def test_ticket_aging_and_inventory_reports(client: TestClient, it_staff: dict) -> None:
    aging = client.get("/reports/ticket-aging", headers=it_staff["headers"])
    assert aging.status_code == 200
    body = aging.json()
    assert "items" in body
    assert body["total"] == len(body["items"])
    if body["items"]:
        assert "age_hours" in body["items"][0]

    inventory = client.get(
        "/reports/inventory-awaiting-review",
        headers=it_staff["headers"],
    )
    assert inventory.status_code == 200
    assert "items" in inventory.json()


def test_resolution_times_empty_range_and_reopened(
    client: TestClient,
    requester_a: dict,
    it_staff: dict,
) -> None:
    # Empty future window → no rows.
    empty = client.get(
        "/reports/resolution-times",
        headers=it_staff["headers"],
        params={
            "start_at": "2099-01-01T00:00:00Z",
            "end_at": "2099-01-02T00:00:00Z",
        },
    )
    assert empty.status_code == 200
    assert empty.json()["items"] == []
    assert "reopened_handling" in empty.json()["definition"]

    # Create resolved ticket, reopen, re-resolve — fixture for reopen handling.
    created = create_open_ticket(client, requester_a["headers"], subject="MTTR reopen fixture")
    tid = created["id"]
    headers = it_staff["headers"]
    for to_status in ("in_progress", "resolved"):
        assert (
            client.post(
                f"/tickets/{tid}/transition",
                headers=headers,
                json={"to_status": to_status},
            ).status_code
            == 200
        )
    assert (
        client.post(
            f"/tickets/{tid}/transition",
            headers=headers,
            json={"to_status": "open", "reason": "Recurred for report fixture"},
        ).status_code
        == 200
    )
    # While open after reopen, resolved_at is cleared — excluded from MTTR.
    mid = client.get("/reports/resolution-times", headers=headers)
    assert mid.status_code == 200

    assert (
        client.post(
            f"/tickets/{tid}/transition",
            headers=headers,
            json={"to_status": "in_progress"},
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/tickets/{tid}/transition",
            headers=headers,
            json={"to_status": "resolved"},
        ).status_code
        == 200
    )

    final = client.get("/reports/resolution-times", headers=headers)
    assert final.status_code == 200
    items = final.json()["items"]
    assert items
    assert sum(i["reopened_ticket_count"] for i in items) >= 1


def test_repeated_incidents_and_export_escaping(
    client: TestClient,
    requester_a: dict,
    it_staff: dict,
) -> None:
    # Force two tickets on same app/asset in a tight window via direct insert for determinism.
    now = datetime.now(timezone.utc)
    with Session(engine) as session:
        for idx in range(2):
            ticket = Ticket(
                subject=f"=CMD repeated {idx}",
                description="+synthetic formula subject test",
                requester_id=requester_a["user_id"],
                assignee_id=None,
                application_id=1,
                asset_id=1,
                priority=TicketPriority.low,
                status=TicketStatus.open,
                created_at=now - timedelta(minutes=idx),
                resolved_at=None,
                updated_at=now,
            )
            session.add(ticket)
            session.flush()
            session.add(
                TicketEvent(
                    ticket_id=ticket.id or 0,
                    actor_id=requester_a["user_id"],
                    event_type=TicketEventType.created,
                    note="fixture",
                    created_at=now,
                )
            )
        session.commit()

    repeated = client.get(
        "/reports/repeated-incidents",
        headers=it_staff["headers"],
        params={"min_count": 2},
    )
    assert repeated.status_code == 200
    assert any(
        row.get("application_id") == 1 and row.get("incident_count", 0) >= 2
        for row in repeated.json()["items"]
    )

    exported = client.get("/reports/export", headers=it_staff["headers"])
    assert exported.status_code == 200
    assert "text/csv" in exported.headers.get("content-type", "")
    text = exported.text
    assert "'=CMD repeated" in text or "'=CMD" in text
    assert "'+synthetic" in text


def test_changes_awaiting_approval_report(
    client: TestClient,
    it_staff: dict,
) -> None:
    propose = client.post(
        "/change-requests",
        headers=it_staff["headers"],
        json={"application_id": 2, "proposed_values": {"version": "awaiting-1"}},
    )
    assert propose.status_code == 201
    report = client.get(
        "/reports/changes-awaiting-approval",
        headers=it_staff["headers"],
    )
    assert report.status_code == 200
    ids = {item["id"] for item in report.json()["items"]}
    assert propose.json()["id"] in ids
