"""Ticket workflow HTTP routes."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException, Query, status
from sqlmodel import col, func, select

from app.deps import CurrentUser, SessionDep, StaffUser, user_role
from app.models import Application, Asset, Ticket, TicketEvent, User
from app.models.enums import TicketEventType, TicketStatus, UserRole
from app.tickets.schemas import (
    ApplicationRead,
    AssetRead,
    TicketCreate,
    TicketEventCreate,
    TicketListResponse,
    TicketRead,
    TicketTransitionRequest,
    UserRead,
)
from app.tickets.service import (
    build_event_note,
    get_ticket_or_404,
    record_audit,
    require_ticket_access,
    serialize_ticket,
    ticket_status,
    utcnow,
    validate_app_asset,
    validate_assignee,
)
from app.tickets.transitions import can_transition, is_reopen

router = APIRouter(tags=["tickets"])


@router.get("/applications", response_model=list[ApplicationRead])
def list_applications(
    session: SessionDep,
    _: CurrentUser,
) -> list[ApplicationRead]:
    apps = session.exec(select(Application).order_by(Application.name)).all()
    return [
        ApplicationRead(
            id=a.id or 0,
            name=a.name,
            version=a.version,
            support_contact=a.support_contact,
        )
        for a in apps
    ]


@router.get("/assets", response_model=list[AssetRead])
def list_assets(
    session: SessionDep,
    _: CurrentUser,
) -> list[AssetRead]:
    assets = session.exec(select(Asset).order_by(Asset.asset_tag)).all()
    return [
        AssetRead(
            id=a.id or 0,
            asset_tag=a.asset_tag,
            category=a.category.value if hasattr(a.category, "value") else str(a.category),
            location=a.location,
            status=a.status.value if hasattr(a.status, "value") else str(a.status),
            application_id=a.application_id,
            notes=getattr(a, "notes", None),
        )
        for a in assets
    ]


@router.get("/users", response_model=list[UserRead])
def list_users(
    session: SessionDep,
    user: CurrentUser,
    role: Optional[str] = Query(default=None),
) -> list[UserRead]:
    # Requesters may only see themselves; staff can list for assignment.
    if user_role(user) == UserRole.requester:
        return [
            UserRead(
                id=user.id or 0,
                username=user.username,
                display_name=user.display_name,
                role=user_role(user).value,
                active=user.active,
            )
        ]
    statement = select(User).where(User.active == True)  # noqa: E712
    if role:
        statement = statement.where(User.role == role)
    users = session.exec(statement.order_by(User.username)).all()
    return [
        UserRead(
            id=u.id or 0,
            username=u.username,
            display_name=u.display_name,
            role=user_role(u).value,
            active=u.active,
        )
        for u in users
    ]


@router.post("/tickets", response_model=TicketRead, status_code=status.HTTP_201_CREATED)
def create_ticket(
    body: TicketCreate,
    session: SessionDep,
    user: CurrentUser,
) -> TicketRead:
    validate_app_asset(session, application_id=body.application_id, asset_id=body.asset_id)
    now = utcnow()
    ticket = Ticket(
        subject=body.subject,
        description=body.description,
        requester_id=user.id or 0,
        assignee_id=None,
        application_id=body.application_id,
        asset_id=body.asset_id,
        priority=body.priority,
        status=TicketStatus.open,
        created_at=now,
        resolved_at=None,
        updated_at=now,
    )
    session.add(ticket)
    session.flush()
    session.add(
        TicketEvent(
            ticket_id=ticket.id or 0,
            actor_id=user.id or 0,
            event_type=TicketEventType.created,
            note="Ticket filed.",
            created_at=now,
        )
    )
    record_audit(
        session,
        actor_id=user.id,
        action="ticket.create",
        entity_type="tickets",
        entity_id=ticket.id or 0,
        changed_fields={"after": {"status": TicketStatus.open.value, "subject": ticket.subject}},
    )
    session.commit()
    session.refresh(ticket)
    return serialize_ticket(session, ticket, include_events=True)


@router.get("/tickets", response_model=TicketListResponse)
def list_tickets(
    session: SessionDep,
    user: CurrentUser,
    status_filter: Optional[TicketStatus] = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> TicketListResponse:
    statement = select(Ticket)
    count_statement = select(func.count()).select_from(Ticket)
    if user_role(user) == UserRole.requester:
        statement = statement.where(Ticket.requester_id == user.id)
        count_statement = count_statement.where(Ticket.requester_id == user.id)
    if status_filter is not None:
        statement = statement.where(Ticket.status == status_filter)
        count_statement = count_statement.where(Ticket.status == status_filter)
    total = int(session.exec(count_statement).one())
    tickets = session.exec(
        statement.order_by(col(Ticket.created_at).desc(), col(Ticket.id).desc())
        .offset(offset)
        .limit(limit)
    ).all()
    return TicketListResponse(
        items=[serialize_ticket(session, t, include_events=False) for t in tickets],
        total=total,
    )


@router.get("/tickets/{ticket_id}", response_model=TicketRead)
def get_ticket(
    ticket_id: int,
    session: SessionDep,
    user: CurrentUser,
) -> TicketRead:
    ticket = get_ticket_or_404(session, ticket_id)
    require_ticket_access(user, ticket)
    return serialize_ticket(session, ticket, include_events=True)


@router.post("/tickets/{ticket_id}/events", response_model=TicketRead)
def add_ticket_event(
    ticket_id: int,
    body: TicketEventCreate,
    session: SessionDep,
    user: StaffUser,
) -> TicketRead:
    ticket = get_ticket_or_404(session, ticket_id)
    allowed_types = {
        TicketEventType.note,
        TicketEventType.escalation,
        TicketEventType.resolution,
        TicketEventType.assigned,
    }
    if body.event_type not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"event_type must be one of: {sorted(t.value for t in allowed_types)}",
        )
    if body.event_type == TicketEventType.escalation and not body.reason:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Escalation requires reason",
        )
    if body.event_type == TicketEventType.resolution and not (
        body.symptoms and body.checks_performed and body.fix and body.verification_result
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Resolution requires symptoms, checks_performed, fix, and verification_result",
        )
    if body.event_type == TicketEventType.note and not body.note:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Note event requires note text",
        )

    now = utcnow()
    assigned_user_id: int | None = None
    if body.event_type == TicketEventType.assigned:
        assignee = validate_assignee(session, body.assignee_id)
        if assignee is None or assignee.id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="assigned event requires assignee_id",
            )
        assigned_user_id = int(assignee.id)
        ticket.assignee_id = assigned_user_id
        if body.priority is not None:
            ticket.priority = body.priority
        ticket.updated_at = now

    note = build_event_note(body)
    if body.event_type == TicketEventType.assigned and not note:
        note = f"Assigned to user_id={assigned_user_id}."

    session.add(
        TicketEvent(
            ticket_id=ticket.id or 0,
            actor_id=user.id or 0,
            event_type=body.event_type,
            note=note,
            created_at=now,
        )
    )
    record_audit(
        session,
        actor_id=user.id,
        action=f"ticket.event.{body.event_type.value}",
        entity_type="tickets",
        entity_id=ticket.id or 0,
        changed_fields={"event_type": body.event_type.value},
    )
    session.add(ticket)
    session.commit()
    session.refresh(ticket)
    return serialize_ticket(session, ticket, include_events=True)


@router.post("/tickets/{ticket_id}/transition", response_model=TicketRead)
def transition_ticket(
    ticket_id: int,
    body: TicketTransitionRequest,
    session: SessionDep,
    user: StaffUser,
) -> TicketRead:
    ticket = get_ticket_or_404(session, ticket_id)
    current = ticket_status(ticket)
    target = body.to_status

    if not can_transition(current, target):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid transition {current.value} → {target.value}",
        )
    if is_reopen(current, target) and not (body.reason and body.reason.strip()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Reopen requires a reason",
        )

    now = utcnow()
    before = {
        "status": current.value,
        "assignee_id": ticket.assignee_id,
        "priority": str(ticket.priority),
        "resolved_at": ticket.resolved_at.isoformat() if ticket.resolved_at else None,
    }

    if body.assignee_id is not None:
        assignee = validate_assignee(session, body.assignee_id)
        if assignee is None or assignee.id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unknown assignee_id",
            )
        assigned_user_id = int(assignee.id)
        ticket.assignee_id = assigned_user_id
        session.add(
            TicketEvent(
                ticket_id=ticket.id or 0,
                actor_id=user.id or 0,
                event_type=TicketEventType.assigned,
                note=f"Assigned to user_id={assigned_user_id} during transition.",
                created_at=now,
            )
        )
    if body.priority is not None:
        ticket.priority = body.priority

    ticket.status = target
    if target == TicketStatus.resolved:
        ticket.resolved_at = now
    if is_reopen(current, target):
        ticket.resolved_at = None
    ticket.updated_at = now

    event_type = TicketEventType.reopen if is_reopen(current, target) else TicketEventType.status_change
    note = body.reason or f"Status changed {current.value} → {target.value}."
    if is_reopen(current, target):
        note = f"Reopened: {body.reason}"

    session.add(
        TicketEvent(
            ticket_id=ticket.id or 0,
            actor_id=user.id or 0,
            event_type=event_type,
            note=note,
            created_at=now,
        )
    )
    record_audit(
        session,
        actor_id=user.id,
        action="ticket.transition",
        entity_type="tickets",
        entity_id=ticket.id or 0,
        changed_fields={
            "before": before,
            "after": {
                "status": target.value,
                "assignee_id": ticket.assignee_id,
                "priority": str(ticket.priority),
                "resolved_at": ticket.resolved_at.isoformat() if ticket.resolved_at else None,
            },
        },
    )
    session.add(ticket)
    session.commit()
    session.refresh(ticket)
    return serialize_ticket(session, ticket, include_events=True)
