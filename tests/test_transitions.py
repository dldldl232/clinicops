"""Unit tests for ticket transition rules."""

from app.models.enums import TicketStatus
from app.tickets.transitions import can_transition, is_reopen


def test_allowed_happy_path() -> None:
    assert can_transition(TicketStatus.open, TicketStatus.in_progress)
    assert can_transition(TicketStatus.in_progress, TicketStatus.resolved)
    assert can_transition(TicketStatus.resolved, TicketStatus.closed)
    assert can_transition(TicketStatus.resolved, TicketStatus.open)


def test_disallowed_jumps() -> None:
    assert not can_transition(TicketStatus.open, TicketStatus.closed)
    assert not can_transition(TicketStatus.open, TicketStatus.resolved)
    assert not can_transition(TicketStatus.closed, TicketStatus.open)
    assert not can_transition(TicketStatus.in_progress, TicketStatus.open)


def test_reopen_detection() -> None:
    assert is_reopen("resolved", "open")
    assert not is_reopen("open", "in_progress")
