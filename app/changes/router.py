"""Configuration change-request routes."""

from __future__ import annotations

from datetime import date, datetime, timezone

from fastapi import APIRouter, HTTPException, status
from sqlmodel import col, select

from app.changes.schemas import (
    ChangeRequestCreate,
    ChangeRequestRead,
    ChangeVerifyRequest,
    normalize_proposed_values,
)
from app.deps import AdminUser, CurrentUser, SessionDep, StaffUser, user_role
from app.models import Application, ChangeRequest
from app.models.enums import ChangeRequestStatus, UserRole
from app.tickets.service import record_audit

router = APIRouter(tags=["change-requests"])


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _status_value(cr: ChangeRequest) -> str:
    return cr.status.value if hasattr(cr.status, "value") else str(cr.status)


def _serialize(cr: ChangeRequest) -> ChangeRequestRead:
    return ChangeRequestRead(
        id=cr.id or 0,
        application_id=cr.application_id,
        proposer_id=cr.proposer_id,
        approver_id=cr.approver_id,
        status=_status_value(cr),
        proposed_values=cr.proposed_values,
        rollback_note=cr.rollback_note,
        applied_at=cr.applied_at,
        verified_at=cr.verified_at,
        created_at=cr.created_at,
        updated_at=cr.updated_at,
    )


def _get_or_404(session: SessionDep, change_id: int) -> ChangeRequest:
    cr = session.get(ChangeRequest, change_id)
    if cr is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Change request not found")
    return cr


@router.get("/change-requests", response_model=list[ChangeRequestRead])
def list_change_requests(session: SessionDep, user: CurrentUser) -> list[ChangeRequestRead]:
    if user_role(user) == UserRole.requester:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Requesters cannot list change requests",
        )
    rows = session.exec(
        select(ChangeRequest).order_by(
            col(ChangeRequest.created_at).desc(),
            col(ChangeRequest.id).desc(),
        )
    ).all()
    return [_serialize(r) for r in rows]


@router.post(
    "/change-requests",
    response_model=ChangeRequestRead,
    status_code=status.HTTP_201_CREATED,
)
def propose_change(
    body: ChangeRequestCreate,
    session: SessionDep,
    user: StaffUser,
) -> ChangeRequestRead:
    app = session.get(Application, body.application_id)
    if app is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unknown application_id")
    try:
        proposed = normalize_proposed_values(body.proposed_values)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    now = _utcnow()
    before = {
        "version": app.version,
        "support_contact": app.support_contact,
        "configuration_notes": app.configuration_notes,
        "last_reviewed_at": app.last_reviewed_at.isoformat() if app.last_reviewed_at else None,
    }
    cr = ChangeRequest(
        application_id=body.application_id,
        proposer_id=user.id or 0,
        approver_id=None,
        status=ChangeRequestStatus.proposed,
        proposed_values=proposed,
        rollback_note=None,
        created_at=now,
        updated_at=now,
    )
    session.add(cr)
    session.flush()
    record_audit(
        session,
        actor_id=user.id,
        action="change.propose",
        entity_type="change_requests",
        entity_id=cr.id or 0,
        changed_fields={"before": before, "after": {"proposed_values": proposed}},
    )
    session.commit()
    session.refresh(cr)
    return _serialize(cr)


@router.post("/change-requests/{change_id}/approve", response_model=ChangeRequestRead)
def approve_change(
    change_id: int,
    session: SessionDep,
    user: AdminUser,
) -> ChangeRequestRead:
    cr = _get_or_404(session, change_id)
    if _status_value(cr) != ChangeRequestStatus.proposed.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Only proposed changes can be approved (current={_status_value(cr)})",
        )
    now = _utcnow()
    before = {"status": _status_value(cr), "approver_id": cr.approver_id}
    cr.status = ChangeRequestStatus.approved
    cr.approver_id = user.id
    cr.updated_at = now
    record_audit(
        session,
        actor_id=user.id,
        action="change.approve",
        entity_type="change_requests",
        entity_id=cr.id or 0,
        changed_fields={
            "before": before,
            "after": {"status": ChangeRequestStatus.approved.value, "approver_id": user.id},
        },
    )
    session.add(cr)
    session.commit()
    session.refresh(cr)
    return _serialize(cr)


@router.post("/change-requests/{change_id}/apply", response_model=ChangeRequestRead)
def apply_change(
    change_id: int,
    session: SessionDep,
    user: AdminUser,
) -> ChangeRequestRead:
    """Apply approved proposed_values onto the application (PATCH via approved change)."""
    cr = _get_or_404(session, change_id)
    if _status_value(cr) != ChangeRequestStatus.approved.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Only approved changes can be applied (current={_status_value(cr)})",
        )
    app = session.get(Application, cr.application_id)
    if app is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Application missing")

    before = {
        "version": app.version,
        "support_contact": app.support_contact,
        "configuration_notes": app.configuration_notes,
        "last_reviewed_at": app.last_reviewed_at.isoformat() if app.last_reviewed_at else None,
    }
    values = cr.proposed_values or {}
    if "version" in values:
        app.version = str(values["version"])
    if "support_contact" in values:
        app.support_contact = str(values["support_contact"])
    if "configuration_notes" in values:
        app.configuration_notes = (
            None if values["configuration_notes"] is None else str(values["configuration_notes"])
        )
    if "last_reviewed_at" in values:
        raw = values["last_reviewed_at"]
        app.last_reviewed_at = None if raw is None else date.fromisoformat(str(raw))

    now = _utcnow()
    cr.status = ChangeRequestStatus.applied
    cr.applied_at = now
    cr.updated_at = now
    after = {
        "version": app.version,
        "support_contact": app.support_contact,
        "configuration_notes": app.configuration_notes,
        "last_reviewed_at": app.last_reviewed_at.isoformat() if app.last_reviewed_at else None,
    }
    record_audit(
        session,
        actor_id=user.id,
        action="change.apply",
        entity_type="applications",
        entity_id=app.id or 0,
        changed_fields={"before": before, "after": after, "change_request_id": cr.id},
    )
    record_audit(
        session,
        actor_id=user.id,
        action="change.apply",
        entity_type="change_requests",
        entity_id=cr.id or 0,
        changed_fields={
            "before": {"status": ChangeRequestStatus.approved.value},
            "after": {"status": ChangeRequestStatus.applied.value},
        },
    )
    session.add(app)
    session.add(cr)
    session.commit()
    session.refresh(cr)
    return _serialize(cr)


@router.post("/change-requests/{change_id}/verify", response_model=ChangeRequestRead)
def verify_change(
    change_id: int,
    body: ChangeVerifyRequest,
    session: SessionDep,
    user: AdminUser,
) -> ChangeRequestRead:
    cr = _get_or_404(session, change_id)
    if _status_value(cr) != ChangeRequestStatus.applied.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Only applied changes can be verified (current={_status_value(cr)})",
        )
    rollback_note = body.rollback_note.strip()
    if not rollback_note:
        # ISSUE-001: min_length alone allows whitespace that strip() would empty.
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="rollback_note is required and cannot be blank",
        )
    now = _utcnow()
    cr.status = ChangeRequestStatus.verified
    cr.rollback_note = rollback_note
    cr.verified_at = now
    cr.updated_at = now
    record_audit(
        session,
        actor_id=user.id,
        action="change.verify",
        entity_type="change_requests",
        entity_id=cr.id or 0,
        changed_fields={
            "before": {"status": ChangeRequestStatus.applied.value},
            "after": {
                "status": ChangeRequestStatus.verified.value,
                "rollback_note": cr.rollback_note,
            },
        },
    )
    session.add(cr)
    session.commit()
    session.refresh(cr)
    return _serialize(cr)
