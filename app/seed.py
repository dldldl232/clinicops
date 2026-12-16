"""Deterministic synthetic seed for ClinicOps Milestone 1.

Design targets: 3 roles, 12 users, 25 assets, 100 tickets.
No real PII or production credentials.
"""

from __future__ import annotations

import argparse
import random
import sys
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import func, text
from sqlmodel import Session, select

from app.auth import hash_password
from app.db import engine
from app.models import (
    Application,
    Asset,
    AssetCategory,
    AssetStatus,
    AuditEvent,
    ChangeRequest,
    ChangeRequestStatus,
    Ticket,
    TicketEvent,
    TicketEventType,
    TicketPriority,
    TicketStatus,
    User,
    UserRole,
)

RNG_SEED = "clinicops-m1"
# Documented synthetic password for local demo logins only.
SEED_PASSWORD = "ClinicOps-Seed-Only-1"

TARGET_USERS = 12
TARGET_ASSETS = 25
TARGET_TICKETS = 100

USER_SPECS: list[tuple[str, str, UserRole]] = [
    ("req.alex", "Alex Rivera (synthetic)", UserRole.requester),
    ("req.blake", "Blake Nguyen (synthetic)", UserRole.requester),
    ("req.casey", "Casey Patel (synthetic)", UserRole.requester),
    ("req.drew", "Drew Okonkwo (synthetic)", UserRole.requester),
    ("req.eden", "Eden Morales (synthetic)", UserRole.requester),
    ("req.finley", "Finley Cho (synthetic)", UserRole.requester),
    ("req.gray", "Gray Singh (synthetic)", UserRole.requester),
    ("req.harper", "Harper Diaz (synthetic)", UserRole.requester),
    ("it.jordan", "Jordan Lee (IT staff, synthetic)", UserRole.it_staff),
    ("it.morgan", "Morgan Kim (IT staff, synthetic)", UserRole.it_staff),
    ("it.quinn", "Quinn Brooks (IT staff, synthetic)", UserRole.it_staff),
    ("admin.sam", "Sam Ortega (admin, synthetic)", UserRole.administrator),
]

APPLICATION_SPECS: list[tuple[str, str, str, str]] = [
    ("Clinic Scheduling Viewer", "2.4.1", "it-apps@clinicops.example", "Synthetic scheduling viewer config"),
    ("Lab Imaging Bridge", "1.8.0", "lab-support@clinicops.example", "Synthetic imaging bridge notes"),
    ("Headset Content Portal", "0.9.3", "sim-lab@clinicops.example", "Synthetic headset content catalog"),
    ("Inventory Sync Utility", "3.1.0", "it-apps@clinicops.example", "Nightly sync window 02:00–03:00 local"),
    ("Ticket Portal Frontend", "0.1.0", "portal@clinicops.example", "Milestone UI placeholder"),
]

LOCATIONS = [
    "Sim Lab A",
    "Sim Lab B",
    "Preclinical Bay 1",
    "Preclinical Bay 2",
    "Faculty Cubicle Row C",
    "IT Closet North",
    "Reception Kiosk",
]

SUBJECTS = [
    "Cannot launch application",
    "Scanner offline after reboot",
    "Headset tracking drift",
    "Login redirect loop",
    "Printer queue stalled",
    "Shared drive permission denied",
    "Inventory tag mismatch",
    "Version mismatch after update",
    "Audio device not detected",
    "Slow report export",
]


def _fixed_hash() -> str:
    # Fixed salt so seed hashes are identical across runs.
    salt = bytes.fromhex("c1ed1c00000000000000000000000001")
    return hash_password(SEED_PASSWORD, salt=salt)


def _already_seeded(session: Session) -> bool:
    count = session.exec(select(func.count()).select_from(User)).one()
    return int(count) > 0


def seed(session: Session, *, force: bool = False) -> dict[str, int]:
    if _already_seeded(session):
        if not force:
            existing = {
                "roles": len({u.role for u in session.exec(select(User)).all()}),
                "users": session.exec(select(func.count()).select_from(User)).one(),
                "assets": session.exec(select(func.count()).select_from(Asset)).one(),
                "tickets": session.exec(select(func.count()).select_from(Ticket)).one(),
            }
            print(
                "Seed skipped: database already has users. "
                f"Counts users={existing['users']} assets={existing['assets']} "
                f"tickets={existing['tickets']}. Use --force to wipe and reseed."
            )
            return {k: int(v) for k, v in existing.items()}
        # Truncate in FK-safe order.
        session.execute(
            text(
                "TRUNCATE TABLE audit_events, ticket_events, change_requests, "
                "tickets, assets, applications, users RESTART IDENTITY CASCADE"
            )
        )
        session.commit()

    assert len(USER_SPECS) == TARGET_USERS
    assert len({role for _, _, role in USER_SPECS}) == 3

    rng = random.Random(RNG_SEED)
    password_hash = _fixed_hash()
    base_time = datetime(2025, 1, 6, 14, 0, tzinfo=timezone.utc)

    users: list[User] = []
    for username, display_name, role in USER_SPECS:
        user = User(
            username=username,
            display_name=display_name,
            role=role,
            active=True,
            password_hash=password_hash,
            created_at=base_time,
        )
        session.add(user)
        users.append(user)
    session.flush()

    applications: list[Application] = []
    for idx, (name, version, contact, notes) in enumerate(APPLICATION_SPECS):
        app = Application(
            name=name,
            version=version,
            support_contact=contact,
            last_reviewed_at=date(2025, 1, 1) + timedelta(days=idx * 7),
            configuration_notes=notes,
            created_at=base_time,
        )
        session.add(app)
        applications.append(app)
    session.flush()

    categories = list(AssetCategory)
    statuses = list(AssetStatus)
    assets: list[Asset] = []
    for i in range(1, TARGET_ASSETS + 1):
        category = categories[(i - 1) % len(categories)]
        status = statuses[(i - 1) % len(statuses)]
        # Bias toward active devices.
        if i % 5 != 0:
            status = AssetStatus.active
        asset = Asset(
            asset_tag=f"CO-DEV-{i:03d}",
            category=category,
            location=LOCATIONS[(i - 1) % len(LOCATIONS)],
            application_id=applications[(i - 1) % len(applications)].id,
            status=status,
            created_at=base_time + timedelta(minutes=i),
        )
        session.add(asset)
        assets.append(asset)
    session.flush()

    requesters = [u for u in users if u.role == UserRole.requester]
    staff = [u for u in users if u.role == UserRole.it_staff]
    admins = [u for u in users if u.role == UserRole.administrator]
    priorities = list(TicketPriority)
    statuses_cycle = [
        TicketStatus.open,
        TicketStatus.in_progress,
        TicketStatus.resolved,
        TicketStatus.closed,
        TicketStatus.open,
        TicketStatus.in_progress,
        TicketStatus.resolved,
        TicketStatus.closed,
        TicketStatus.open,
        TicketStatus.closed,
    ]

    tickets: list[Ticket] = []
    for i in range(1, TARGET_TICKETS + 1):
        status = statuses_cycle[(i - 1) % len(statuses_cycle)]
        created_at = base_time + timedelta(hours=i)
        resolved_at = None
        if status in (TicketStatus.resolved, TicketStatus.closed):
            resolved_at = created_at + timedelta(hours=6 + (i % 12))
        assignee = staff[(i - 1) % len(staff)] if status != TicketStatus.open else None
        if status == TicketStatus.open and i % 7 == 0:
            assignee = staff[(i - 1) % len(staff)]
        ticket = Ticket(
            subject=f"{SUBJECTS[(i - 1) % len(SUBJECTS)]} #{i:03d}",
            description=(
                f"Synthetic ticket {i:03d}. Reproducible lab issue for seed data. "
                "No real patient or credential content."
            ),
            requester_id=requesters[(i - 1) % len(requesters)].id,
            assignee_id=assignee.id if assignee else None,
            application_id=applications[(i - 1) % len(applications)].id,
            asset_id=assets[(i - 1) % len(assets)].id,
            priority=priorities[(i - 1) % len(priorities)],
            status=status,
            created_at=created_at,
            resolved_at=resolved_at,
            updated_at=resolved_at or created_at + timedelta(hours=1),
        )
        session.add(ticket)
        tickets.append(ticket)
    session.flush()

    for ticket in tickets:
        requester = next(u for u in users if u.id == ticket.requester_id)
        session.add(
            TicketEvent(
                ticket_id=ticket.id,
                actor_id=requester.id,
                event_type=TicketEventType.created,
                note="Ticket filed (seed).",
                created_at=ticket.created_at,
            )
        )
        if ticket.assignee_id:
            session.add(
                TicketEvent(
                    ticket_id=ticket.id,
                    actor_id=ticket.assignee_id,
                    event_type=TicketEventType.assigned,
                    note="Assigned during triage (seed).",
                    created_at=ticket.created_at + timedelta(minutes=15),
                )
            )
        if ticket.status != TicketStatus.open:
            session.add(
                TicketEvent(
                    ticket_id=ticket.id,
                    actor_id=ticket.assignee_id or staff[0].id,
                    event_type=TicketEventType.status_change,
                    note=f"Moved to {ticket.status.value} (seed).",
                    created_at=ticket.created_at + timedelta(hours=1),
                )
            )
        if ticket.status in (TicketStatus.resolved, TicketStatus.closed):
            session.add(
                TicketEvent(
                    ticket_id=ticket.id,
                    actor_id=ticket.assignee_id or staff[0].id,
                    event_type=TicketEventType.resolution,
                    note=(
                        "Symptoms: intermittent failure. Checks: reboot, cable, logs. "
                        "Fix: reset service. Verification: smoke test passed (seed)."
                    ),
                    created_at=ticket.resolved_at or ticket.updated_at,
                )
            )
        if ticket.id % 17 == 0:
            session.add(
                TicketEvent(
                    ticket_id=ticket.id,
                    actor_id=staff[ticket.id % len(staff)].id,
                    event_type=TicketEventType.escalation,
                    note=(
                        "Escalation recorded locally: awaiting vendor callback. "
                        "No external message sent (seed)."
                    ),
                    created_at=ticket.created_at + timedelta(hours=2),
                )
            )

    # A few change requests across lifecycle states.
    change_specs = [
        (ChangeRequestStatus.proposed, None, None),
        (ChangeRequestStatus.approved, admins[0].id, None),
        (ChangeRequestStatus.applied, admins[0].id, None),
        (
            ChangeRequestStatus.verified,
            admins[0].id,
            "Rollback: restore prior version string from backup note (seed).",
        ),
    ]
    for idx, (status, approver_id, rollback) in enumerate(change_specs):
        cr = ChangeRequest(
            application_id=applications[idx % len(applications)].id,
            proposer_id=staff[idx % len(staff)].id,
            approver_id=approver_id,
            status=status,
            proposed_values={
                "version": f"2.{idx}.0-rc",
                "configuration_notes": f"Proposed note {idx} (seed)",
            },
            rollback_note=rollback,
            created_at=base_time + timedelta(days=idx),
            updated_at=base_time + timedelta(days=idx, hours=2),
        )
        session.add(cr)
        session.flush()
        session.add(
            AuditEvent(
                actor_id=staff[idx % len(staff)].id,
                action="change.propose",
                entity_type="change_requests",
                entity_id=cr.id,
                changed_fields={"after": cr.proposed_values},
                created_at=cr.created_at,
            )
        )
        if approver_id:
            session.add(
                AuditEvent(
                    actor_id=approver_id,
                    action="change.approve",
                    entity_type="change_requests",
                    entity_id=cr.id,
                    changed_fields={
                        "before": {"status": "proposed"},
                        "after": {"status": status.value},
                    },
                    created_at=cr.updated_at,
                )
            )

    # Extra audit samples for ticket transitions.
    for ticket in tickets[:10]:
        session.add(
            AuditEvent(
                actor_id=ticket.assignee_id or staff[0].id,
                action="ticket.seed",
                entity_type="tickets",
                entity_id=ticket.id,
                changed_fields={"status": {"after": ticket.status.value}},
                created_at=ticket.updated_at,
            )
        )

    # Touch rng so future expansions stay stable if we add more randomness.
    _ = [rng.random() for _ in range(8)]

    session.commit()

    role_count = len({u.role for u in users})
    counts = {
        "roles": role_count,
        "users": len(users),
        "applications": len(applications),
        "assets": len(assets),
        "tickets": len(tickets),
        "change_requests": len(change_specs),
    }
    print(
        "Seed complete (synthetic data): "
        f"roles={counts['roles']} users={counts['users']} "
        f"assets={counts['assets']} tickets={counts['tickets']} "
        f"applications={counts['applications']} "
        f"change_requests={counts['change_requests']}"
    )
    print(f"Synthetic demo password for all seed users: {SEED_PASSWORD}")
    return counts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Seed ClinicOps synthetic data")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Truncate application tables and reseed (destructive)",
    )
    args = parser.parse_args(argv)
    with Session(engine) as session:
        was_seeded = _already_seeded(session)
        counts = seed(session, force=args.force)
    # Skipped reseed on a non-empty DB is success (counts may exceed design targets
    # after API tests create extra tickets). Fresh/forced seed must match targets.
    if was_seeded and not args.force:
        return 0
    ok = (
        counts["roles"] == 3
        and counts["users"] == TARGET_USERS
        and counts["assets"] == TARGET_ASSETS
        and counts["tickets"] == TARGET_TICKETS
    )
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
