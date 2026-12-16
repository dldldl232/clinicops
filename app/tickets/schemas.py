"""Pydantic schemas for ticket APIs."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.models.enums import TicketEventType, TicketPriority, TicketStatus


class TicketCreate(BaseModel):
    subject: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=10_000)
    application_id: Optional[int] = None
    asset_id: Optional[int] = None
    priority: TicketPriority = TicketPriority.medium


class TicketEventCreate(BaseModel):
    event_type: TicketEventType
    note: Optional[str] = Field(default=None, max_length=10_000)
    # Escalation fields (local record only — no external messages).
    reason: Optional[str] = Field(default=None, max_length=2_000)
    intended_owner: Optional[str] = Field(default=None, max_length=200)
    next_action: Optional[str] = Field(default=None, max_length=2_000)
    # Resolution fields.
    symptoms: Optional[str] = Field(default=None, max_length=2_000)
    checks_performed: Optional[str] = Field(default=None, max_length=2_000)
    fix: Optional[str] = Field(default=None, max_length=2_000)
    verification_result: Optional[str] = Field(default=None, max_length=2_000)
    # Assignment helper when event_type=assigned.
    assignee_id: Optional[int] = None
    priority: Optional[TicketPriority] = None


class TicketTransitionRequest(BaseModel):
    to_status: TicketStatus
    reason: Optional[str] = Field(default=None, max_length=2_000)
    assignee_id: Optional[int] = None
    priority: Optional[TicketPriority] = None


class TicketEventRead(BaseModel):
    id: int
    ticket_id: int
    actor_id: int
    actor_username: Optional[str] = None
    event_type: str
    note: Optional[str] = None
    created_at: datetime


class TicketRead(BaseModel):
    id: int
    subject: str
    description: str
    requester_id: int
    requester_username: Optional[str] = None
    assignee_id: Optional[int] = None
    assignee_username: Optional[str] = None
    application_id: Optional[int] = None
    asset_id: Optional[int] = None
    priority: str
    status: str
    created_at: datetime
    resolved_at: Optional[datetime] = None
    updated_at: datetime
    events: list[TicketEventRead] = Field(default_factory=list)


class TicketListResponse(BaseModel):
    items: list[TicketRead]
    total: int


class ApplicationRead(BaseModel):
    id: int
    name: str
    version: str
    support_contact: str


class AssetRead(BaseModel):
    id: int
    asset_tag: str
    category: str
    location: str
    status: str
    application_id: Optional[int] = None
    notes: Optional[str] = None


class UserRead(BaseModel):
    id: int
    username: str
    display_name: str
    role: str
    active: bool
