"""Ticket status transition rules (Milestone 2)."""

from __future__ import annotations

from app.models.enums import TicketStatus

# Allowed directed edges. Reopen is resolved → open and requires a reason.
ALLOWED_TRANSITIONS: dict[TicketStatus, set[TicketStatus]] = {
    TicketStatus.open: {TicketStatus.in_progress},
    TicketStatus.in_progress: {TicketStatus.resolved},
    TicketStatus.resolved: {TicketStatus.closed, TicketStatus.open},
    TicketStatus.closed: set(),
}


def can_transition(current: TicketStatus | str, target: TicketStatus | str) -> bool:
    current_status = TicketStatus(current)
    target_status = TicketStatus(target)
    return target_status in ALLOWED_TRANSITIONS[current_status]


def is_reopen(current: TicketStatus | str, target: TicketStatus | str) -> bool:
    return TicketStatus(current) == TicketStatus.resolved and TicketStatus(target) == TicketStatus.open
