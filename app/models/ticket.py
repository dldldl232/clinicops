"""Support ticket model."""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, Index, Integer, String, Text, text
from sqlmodel import Field, SQLModel

from app.models.enums import TicketPriority, TicketStatus


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Ticket(SQLModel, table=True):
    __tablename__ = "tickets"
    __table_args__ = (
        CheckConstraint(
            "priority IN ('low', 'medium', 'high', 'critical')",
            name="ck_tickets_priority",
        ),
        CheckConstraint(
            "status IN ('open', 'in_progress', 'resolved', 'closed')",
            name="ck_tickets_status",
        ),
        Index("ix_tickets_status_created_at", "status", "created_at"),
        Index("ix_tickets_application_id", "application_id"),
        Index("ix_tickets_asset_id", "asset_id"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    subject: str = Field(sa_column=Column(String(200), nullable=False))
    description: str = Field(sa_column=Column(Text, nullable=False))
    requester_id: int = Field(
        sa_column=Column(Integer, ForeignKey("users.id"), nullable=False),
    )
    assignee_id: Optional[int] = Field(
        default=None,
        sa_column=Column(Integer, ForeignKey("users.id"), nullable=True),
    )
    application_id: Optional[int] = Field(
        default=None,
        sa_column=Column(
            Integer,
            ForeignKey("applications.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    asset_id: Optional[int] = Field(
        default=None,
        sa_column=Column(
            Integer,
            ForeignKey("assets.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    priority: TicketPriority = Field(sa_column=Column(String(16), nullable=False))
    status: TicketStatus = Field(sa_column=Column(String(32), nullable=False))
    created_at: datetime = Field(
        default_factory=utcnow,
        sa_column=Column(
            DateTime(timezone=True),
            nullable=False,
            server_default=text("CURRENT_TIMESTAMP"),
        ),
    )
    resolved_at: Optional[datetime] = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
    )
    updated_at: datetime = Field(
        default_factory=utcnow,
        sa_column=Column(
            DateTime(timezone=True),
            nullable=False,
            server_default=text("CURRENT_TIMESTAMP"),
        ),
    )
