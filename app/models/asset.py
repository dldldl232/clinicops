"""Lab / workstation asset inventory."""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, Integer, String, Text, text
from sqlmodel import Field, SQLModel

from app.models.enums import AssetCategory, AssetStatus


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Asset(SQLModel, table=True):
    __tablename__ = "assets"
    __table_args__ = (
        CheckConstraint(
            "category IN ('workstation', 'scanner', 'mixed_reality_headset')",
            name="ck_assets_category",
        ),
        CheckConstraint(
            "status IN ('active', 'awaiting_review', 'retired')",
            name="ck_assets_status",
        ),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    asset_tag: str = Field(sa_column=Column(String(64), nullable=False, unique=True))
    category: AssetCategory = Field(sa_column=Column(String(32), nullable=False))
    location: str = Field(sa_column=Column(String(120), nullable=False))
    application_id: Optional[int] = Field(
        default=None,
        sa_column=Column(
            Integer,
            ForeignKey("applications.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    status: AssetStatus = Field(sa_column=Column(String(32), nullable=False))
    notes: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    created_at: datetime = Field(
        default_factory=utcnow,
        sa_column=Column(
            DateTime(timezone=True),
            nullable=False,
            server_default=text("CURRENT_TIMESTAMP"),
        ),
    )
