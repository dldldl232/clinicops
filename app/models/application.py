"""Application configuration record."""

from datetime import date, datetime, timezone
from typing import Optional

from sqlalchemy import Column, Date, DateTime, String, Text, text
from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Application(SQLModel, table=True):
    __tablename__ = "applications"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(sa_column=Column(String(120), nullable=False, unique=True))
    version: str = Field(sa_column=Column(String(64), nullable=False))
    support_contact: str = Field(sa_column=Column(String(120), nullable=False))
    last_reviewed_at: Optional[date] = Field(
        default=None,
        sa_column=Column(Date, nullable=True),
    )
    configuration_notes: Optional[str] = Field(
        default=None,
        sa_column=Column(Text, nullable=True),
    )
    created_at: datetime = Field(
        default_factory=utcnow,
        sa_column=Column(
            DateTime(timezone=True),
            nullable=False,
            server_default=text("CURRENT_TIMESTAMP"),
        ),
    )
