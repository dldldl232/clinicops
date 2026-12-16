"""Application configuration change requests."""

from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, Integer, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, SQLModel

from app.models.enums import ChangeRequestStatus


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ChangeRequest(SQLModel, table=True):
    __tablename__ = "change_requests"
    __table_args__ = (
        CheckConstraint(
            "status IN ('proposed', 'approved', 'applied', 'verified')",
            name="ck_change_requests_status",
        ),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    application_id: int = Field(
        sa_column=Column(Integer, ForeignKey("applications.id"), nullable=False),
    )
    proposer_id: int = Field(
        sa_column=Column(Integer, ForeignKey("users.id"), nullable=False),
    )
    approver_id: Optional[int] = Field(
        default=None,
        sa_column=Column(Integer, ForeignKey("users.id"), nullable=True),
    )
    status: ChangeRequestStatus = Field(sa_column=Column(String(32), nullable=False))
    proposed_values: dict[str, Any] = Field(
        sa_column=Column(JSONB, nullable=False),
    )
    rollback_note: Optional[str] = Field(
        default=None,
        sa_column=Column(Text, nullable=True),
    )
    applied_at: Optional[datetime] = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
    )
    verified_at: Optional[datetime] = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
    )
    created_at: datetime = Field(
        default_factory=utcnow,
        sa_column=Column(
            DateTime(timezone=True),
            nullable=False,
            server_default=text("CURRENT_TIMESTAMP"),
        ),
    )
    updated_at: datetime = Field(
        default_factory=utcnow,
        sa_column=Column(
            DateTime(timezone=True),
            nullable=False,
            server_default=text("CURRENT_TIMESTAMP"),
        ),
    )
