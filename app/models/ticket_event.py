"""Ticket event / timeline entries."""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, Index, Integer, String, Text, text
from sqlmodel import Field, SQLModel

from app.models.enums import TicketEventType


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TicketEvent(SQLModel, table=True):
    __tablename__ = "ticket_events"
    __table_args__ = (
        CheckConstraint(
            "event_type IN ("
            "'created', 'assigned', 'status_change', 'note', "
            "'escalation', 'resolution', 'reopen'"
            ")",
            name="ck_ticket_events_event_type",
        ),
        Index("ix_ticket_events_ticket_created", "ticket_id", "created_at"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    ticket_id: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey("tickets.id", ondelete="CASCADE"),
            nullable=False,
        ),
    )
    actor_id: int = Field(
        sa_column=Column(Integer, ForeignKey("users.id"), nullable=False),
    )
    event_type: TicketEventType = Field(sa_column=Column(String(32), nullable=False))
    note: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    created_at: datetime = Field(
        default_factory=utcnow,
        sa_column=Column(
            DateTime(timezone=True),
            nullable=False,
            server_default=text("CURRENT_TIMESTAMP"),
        ),
    )
