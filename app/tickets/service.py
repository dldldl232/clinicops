"""Ticket domain helpers: access checks, serialization, event notes."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlmodel import Session, col, select

from app.deps import user_role
from app.models import Application, Asset, AuditEvent, Ticket, TicketEvent, User
from app.models.enums import TicketEventType, TicketStatus, UserRole
from app.tickets.schemas import (
    TicketEventCreate,
    TicketEventRead,
    TicketRead,
)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def can_view_ticket(user: User, ticket: Ticket) -> bool:
    role = user_role(user)
    if role in (UserRole.it_staff, UserRole.administrator):
        return True
    return ticket.requester_id == user.id


def require_ticket_access(user: User, ticket: Ticket) -> None:
    if not can_view_ticket(user, ticket):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not allowed to access this ticket",
        )


def get_ticket_or_404(session: Session, ticket_id: int) -> Ticket:
    ticket = session.get(Ticket, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    return ticket


def username_map(session: Session, user_ids: set[int]) -> dict[int, str]:
    if not user_ids:
        return {}
    users = session.exec(select(User).where(col(User.id).in_(user_ids))).all()
    return {u.id: u.username for u in users if u.id is not None}


def serialize_ticket(
    session: Session,
    ticket: Ticket,
    *,
    include_events: bool = False,
) -> TicketRead:
    events: list[TicketEvent] = []
    if include_events:
        events = session.exec(
            select(TicketEvent)
            .where(TicketEvent.ticket_id == ticket.id)
            .order_by(TicketEvent.created_at, TicketEvent.id)
        ).all()

    ids: set[int] = {ticket.requester_id}
    if ticket.assignee_id:
        ids.add(ticket.assignee_id)
    for event in events:
        ids.add(event.actor_id)
    names = username_map(session, ids)

    event_reads = [
        TicketEventRead(
            id=e.id or 0,
            ticket_id=e.ticket_id,
            actor_id=e.actor_id,
            actor_username=names.get(e.actor_id),
            event_type=e.event_type.value if hasattr(e.event_type, "value") else str(e.event_type),
            note=e.note,
            created_at=e.created_at,
        )
        for e in events
    ]

    return TicketRead(
        id=ticket.id or 0,
        subject=ticket.subject,
        description=ticket.description,
        requester_id=ticket.requester_id,
        requester_username=names.get(ticket.requester_id),
        assignee_id=ticket.assignee_id,
        assignee_username=names.get(ticket.assignee_id) if ticket.assignee_id else None,
        application_id=ticket.application_id,
        asset_id=ticket.asset_id,
        priority=ticket.priority.value if hasattr(ticket.priority, "value") else str(ticket.priority),
        status=ticket.status.value if hasattr(ticket.status, "value") else str(ticket.status),
        created_at=ticket.created_at,
        resolved_at=ticket.resolved_at,
        updated_at=ticket.updated_at,
        events=event_reads,
    )


def validate_app_asset(
    session: Session,
    *,
    application_id: int | None,
    asset_id: int | None,
) -> None:
    if application_id is not None and session.get(Application, application_id) is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unknown application_id")
    if asset_id is not None and session.get(Asset, asset_id) is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unknown asset_id")


def validate_assignee(session: Session, assignee_id: int | None) -> User | None:
    if assignee_id is None:
        return None
    user = session.get(User, assignee_id)
    if user is None or not user.active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unknown assignee_id")
    role = user_role(user)
    if role not in (UserRole.it_staff, UserRole.administrator):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Assignee must be IT staff or administrator",
        )
    return user


def build_event_note(body: TicketEventCreate) -> str:
    et = body.event_type
    if et == TicketEventType.escalation:
        parts = [
            "Escalation recorded locally (no external message sent).",
            f"Reason: {body.reason or '(none)'}",
            f"Intended owner: {body.intended_owner or '(none)'}",
            f"Next action: {body.next_action or '(none)'}",
        ]
        if body.note:
            parts.append(f"Note: {body.note}")
        return "\n".join(parts)
    if et == TicketEventType.resolution:
        parts = [
            f"Symptoms: {body.symptoms or '(none)'}",
            f"Checks performed: {body.checks_performed or '(none)'}",
            f"Fix: {body.fix or '(none)'}",
            f"Verification result: {body.verification_result or '(none)'}",
        ]
        if body.note:
            parts.append(f"Note: {body.note}")
        return "\n".join(parts)
    if body.note:
        return body.note
    return ""


def record_audit(
    session: Session,
    *,
    actor_id: int | None,
    action: str,
    entity_type: str,
    entity_id: int,
    changed_fields: dict | None,
) -> None:
    session.add(
        AuditEvent(
            actor_id=actor_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            changed_fields=changed_fields,
            created_at=utcnow(),
        )
    )


def ticket_status(ticket: Ticket) -> TicketStatus:
    return ticket.status if isinstance(ticket.status, TicketStatus) else TicketStatus(str(ticket.status))
