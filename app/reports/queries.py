"""Parameterized SQL report queries (repository layer).

Timestamp definitions
---------------------
ticket-aging
  age_hours = now() - tickets.created_at for tickets in open|in_progress.

resolution-times (MTTR)
  resolution_seconds = EXTRACT(EPOCH FROM (resolved_at - created_at))
  Includes only tickets with status in (resolved, closed) and resolved_at IS NOT NULL.
  Reopened handling: M2 clears resolved_at on reopen, so currently-open reopened tickets
  are excluded until they are resolved again. After re-resolve, the interval is
  current resolved_at - original created_at. was_reopened is true when a reopen
  ticket_event exists for that ticket.

repeated-incidents
  Count of tickets per application_id / asset_id with created_at in [start, end].

inventory-awaiting-review
  assets.status = 'awaiting_review'

changes-awaiting-approval
  change_requests.status = 'proposed'
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from sqlalchemy import text
from sqlmodel import Session

TICKET_AGING_SQL = text(
    """
    SELECT
        t.id AS ticket_id,
        t.subject,
        t.priority,
        t.status,
        t.application_id,
        a.name AS application_name,
        t.created_at,
        ROUND(EXTRACT(EPOCH FROM (NOW() - t.created_at)) / 3600.0, 2) AS age_hours
    FROM tickets t
    LEFT JOIN applications a ON a.id = t.application_id
    WHERE t.status IN ('open', 'in_progress')
    ORDER BY age_hours DESC, t.id
    """
)

RESOLUTION_TIMES_SQL = text(
    """
    SELECT
        COALESCE(ast.category, 'unassigned') AS category,
        COUNT(*)::int AS ticket_count,
        ROUND(AVG(EXTRACT(EPOCH FROM (t.resolved_at - t.created_at))), 2) AS mean_seconds,
        ROUND(MIN(EXTRACT(EPOCH FROM (t.resolved_at - t.created_at))), 2) AS min_seconds,
        ROUND(MAX(EXTRACT(EPOCH FROM (t.resolved_at - t.created_at))), 2) AS max_seconds,
        COUNT(*) FILTER (
            WHERE EXISTS (
                SELECT 1 FROM ticket_events e
                WHERE e.ticket_id = t.id AND e.event_type = 'reopen'
            )
        )::int AS reopened_ticket_count
    FROM tickets t
    LEFT JOIN assets ast ON ast.id = t.asset_id
    WHERE t.status IN ('resolved', 'closed')
      AND t.resolved_at IS NOT NULL
      AND (:start_at IS NULL OR t.resolved_at >= :start_at)
      AND (:end_at IS NULL OR t.resolved_at < :end_at)
    GROUP BY COALESCE(ast.category, 'unassigned')
    ORDER BY category
    """
)

REPEATED_INCIDENTS_SQL = text(
    """
    SELECT
        t.application_id,
        app.name AS application_name,
        t.asset_id,
        ast.asset_tag,
        COUNT(*)::int AS incident_count,
        MIN(t.created_at) AS first_seen,
        MAX(t.created_at) AS last_seen
    FROM tickets t
    LEFT JOIN applications app ON app.id = t.application_id
    LEFT JOIN assets ast ON ast.id = t.asset_id
    WHERE (:start_at IS NULL OR t.created_at >= :start_at)
      AND (:end_at IS NULL OR t.created_at < :end_at)
      AND (t.application_id IS NOT NULL OR t.asset_id IS NOT NULL)
    GROUP BY t.application_id, app.name, t.asset_id, ast.asset_tag
    HAVING COUNT(*) >= :min_count
    ORDER BY incident_count DESC, application_name NULLS LAST, asset_tag NULLS LAST
    """
)

INVENTORY_AWAITING_REVIEW_SQL = text(
    """
    SELECT
        id,
        asset_tag,
        category,
        location,
        status,
        application_id,
        created_at
    FROM assets
    WHERE status = 'awaiting_review'
    ORDER BY asset_tag
    """
)

CHANGES_AWAITING_APPROVAL_SQL = text(
    """
    SELECT
        cr.id,
        cr.application_id,
        app.name AS application_name,
        cr.proposer_id,
        cr.status,
        cr.proposed_values,
        cr.created_at
    FROM change_requests cr
    JOIN applications app ON app.id = cr.application_id
    WHERE cr.status = 'proposed'
    ORDER BY cr.created_at
    """
)

EXPORT_TICKETS_SQL = text(
    """
    SELECT
        t.id,
        t.subject,
        t.description,
        t.priority,
        t.status,
        u.username AS requester_username,
        t.created_at,
        t.resolved_at
    FROM tickets t
    JOIN users u ON u.id = t.requester_id
    WHERE (:start_at IS NULL OR t.created_at >= :start_at)
      AND (:end_at IS NULL OR t.created_at < :end_at)
    ORDER BY t.id
    """
)


def _rows(session: Session, statement: Any, params: Optional[dict] = None) -> list[dict[str, Any]]:
    result = session.execute(statement, params or {})
    mapping = result.mappings().all()
    return [dict(row) for row in mapping]


def ticket_aging(session: Session) -> list[dict[str, Any]]:
    return _rows(session, TICKET_AGING_SQL)


def resolution_times(
    session: Session,
    *,
    start_at: Optional[datetime] = None,
    end_at: Optional[datetime] = None,
) -> list[dict[str, Any]]:
    return _rows(
        session,
        RESOLUTION_TIMES_SQL,
        {"start_at": start_at, "end_at": end_at},
    )


def repeated_incidents(
    session: Session,
    *,
    start_at: Optional[datetime] = None,
    end_at: Optional[datetime] = None,
    min_count: int = 2,
) -> list[dict[str, Any]]:
    return _rows(
        session,
        REPEATED_INCIDENTS_SQL,
        {"start_at": start_at, "end_at": end_at, "min_count": min_count},
    )


def inventory_awaiting_review(session: Session) -> list[dict[str, Any]]:
    return _rows(session, INVENTORY_AWAITING_REVIEW_SQL)


def changes_awaiting_approval(session: Session) -> list[dict[str, Any]]:
    return _rows(session, CHANGES_AWAITING_APPROVAL_SQL)


def export_tickets(
    session: Session,
    *,
    start_at: Optional[datetime] = None,
    end_at: Optional[datetime] = None,
) -> list[dict[str, Any]]:
    return _rows(
        session,
        EXPORT_TICKETS_SQL,
        {"start_at": start_at, "end_at": end_at},
    )
