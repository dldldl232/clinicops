"""Change-request schemas."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class ChangeRequestCreate(BaseModel):
    application_id: int
    proposed_values: dict[str, Any] = Field(
        description="Allowed keys: version, support_contact, configuration_notes, last_reviewed_at",
    )


class ChangeRequestRead(BaseModel):
    id: int
    application_id: int
    proposer_id: int
    approver_id: Optional[int] = None
    status: str
    proposed_values: dict[str, Any]
    rollback_note: Optional[str] = None
    applied_at: Optional[datetime] = None
    verified_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class ChangeVerifyRequest(BaseModel):
    rollback_note: str = Field(min_length=1, max_length=5_000)


ALLOWED_PROPOSED_KEYS = {
    "version",
    "support_contact",
    "configuration_notes",
    "last_reviewed_at",
}


def normalize_proposed_values(values: dict[str, Any]) -> dict[str, Any]:
    unknown = set(values) - ALLOWED_PROPOSED_KEYS
    if unknown:
        raise ValueError(f"Unsupported proposed_values keys: {sorted(unknown)}")
    if not values:
        raise ValueError("proposed_values must not be empty")
    normalized = dict(values)
    if "last_reviewed_at" in normalized and normalized["last_reviewed_at"] is not None:
        raw = normalized["last_reviewed_at"]
        if isinstance(raw, date) and not isinstance(raw, datetime):
            normalized["last_reviewed_at"] = raw.isoformat()
        elif isinstance(raw, str):
            date.fromisoformat(raw)  # validate
            normalized["last_reviewed_at"] = raw
        else:
            raise ValueError("last_reviewed_at must be an ISO date string")
    return normalized
