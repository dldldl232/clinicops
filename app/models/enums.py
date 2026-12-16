"""Shared string enums for ClinicOps domain values."""

from enum import Enum


class UserRole(str, Enum):
    requester = "requester"
    it_staff = "it_staff"
    administrator = "administrator"


class AssetCategory(str, Enum):
    workstation = "workstation"
    scanner = "scanner"
    mixed_reality_headset = "mixed_reality_headset"


class AssetStatus(str, Enum):
    active = "active"
    awaiting_review = "awaiting_review"
    retired = "retired"


class TicketPriority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class TicketStatus(str, Enum):
    open = "open"
    in_progress = "in_progress"
    resolved = "resolved"
    closed = "closed"


class TicketEventType(str, Enum):
    created = "created"
    assigned = "assigned"
    status_change = "status_change"
    note = "note"
    escalation = "escalation"
    resolution = "resolution"
    reopen = "reopen"


class ChangeRequestStatus(str, Enum):
    proposed = "proposed"
    approved = "approved"
    applied = "applied"
    verified = "verified"
