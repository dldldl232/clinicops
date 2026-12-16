"""Report HTTP routes (staff/admin only)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query, status
from fastapi.responses import PlainTextResponse

from app.deps import SessionDep, StaffUser, user_role
from app.models.enums import UserRole
from app.reports import queries
from app.reports.csv_escape import rows_to_csv

router = APIRouter(prefix="/reports", tags=["reports"])


def _deny_requesters(user: StaffUser) -> None:
    # StaffUser already excludes requesters; keep explicit guard for clarity.
    if user_role(user) == UserRole.requester:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")


def _jsonable(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for row in rows:
        item: dict[str, Any] = {}
        for key, value in row.items():
            if isinstance(value, datetime):
                item[key] = value.isoformat()
            else:
                item[key] = value
        out.append(item)
    return out


@router.get("/ticket-aging")
def report_ticket_aging(session: SessionDep, user: StaffUser) -> dict[str, Any]:
    _deny_requesters(user)
    rows = queries.ticket_aging(session)
    return {"items": _jsonable(rows), "total": len(rows)}


@router.get("/resolution-times")
def report_resolution_times(
    session: SessionDep,
    user: StaffUser,
    start_at: Optional[datetime] = Query(default=None),
    end_at: Optional[datetime] = Query(default=None),
) -> dict[str, Any]:
    _deny_requesters(user)
    rows = queries.resolution_times(session, start_at=start_at, end_at=end_at)
    return {
        "definition": {
            "resolution_seconds": "resolved_at - created_at",
            "included_statuses": ["resolved", "closed"],
            "reopened_handling": (
                "Tickets reopened in M2 clear resolved_at and are excluded until "
                "resolved again; reopened_ticket_count counts resolved/closed tickets "
                "that have a reopen event."
            ),
        },
        "items": _jsonable(rows),
        "total": len(rows),
    }


@router.get("/repeated-incidents")
def report_repeated_incidents(
    session: SessionDep,
    user: StaffUser,
    start_at: Optional[datetime] = Query(default=None),
    end_at: Optional[datetime] = Query(default=None),
    min_count: int = Query(default=2, ge=1, le=1000),
) -> dict[str, Any]:
    _deny_requesters(user)
    rows = queries.repeated_incidents(
        session,
        start_at=start_at,
        end_at=end_at,
        min_count=min_count,
    )
    return {"items": _jsonable(rows), "total": len(rows), "min_count": min_count}


@router.get("/inventory-awaiting-review")
def report_inventory_awaiting_review(session: SessionDep, user: StaffUser) -> dict[str, Any]:
    _deny_requesters(user)
    rows = queries.inventory_awaiting_review(session)
    return {"items": _jsonable(rows), "total": len(rows)}


@router.get("/changes-awaiting-approval")
def report_changes_awaiting_approval(session: SessionDep, user: StaffUser) -> dict[str, Any]:
    _deny_requesters(user)
    rows = queries.changes_awaiting_approval(session)
    return {"items": _jsonable(rows), "total": len(rows)}


@router.get("/export")
def report_export(
    session: SessionDep,
    user: StaffUser,
    start_at: Optional[datetime] = Query(default=None),
    end_at: Optional[datetime] = Query(default=None),
) -> PlainTextResponse:
    _deny_requesters(user)
    rows = queries.export_tickets(session, start_at=start_at, end_at=end_at)
    headers = [
        "id",
        "subject",
        "description",
        "priority",
        "status",
        "requester_username",
        "created_at",
        "resolved_at",
    ]
    csv_rows = [
        [
            r.get("id"),
            r.get("subject"),
            r.get("description"),
            r.get("priority"),
            r.get("status"),
            r.get("requester_username"),
            r.get("created_at"),
            r.get("resolved_at"),
        ]
        for r in rows
    ]
    content = rows_to_csv(headers, csv_rows)
    return PlainTextResponse(
        content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="clinicops-tickets.csv"'},
    )
