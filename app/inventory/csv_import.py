"""CSV inventory validation and import (all-or-nothing)."""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Session, select

from app.models import Application, Asset
from app.models.enums import AssetCategory, AssetStatus

REQUIRED_COLUMNS = ("asset_tag", "category", "location", "status")
OPTIONAL_COLUMNS = ("application_id", "notes")
VALID_CATEGORIES = {c.value for c in AssetCategory}
VALID_STATUSES = {s.value for s in AssetStatus}


@dataclass
class RowError:
    row_number: int  # 1-based data row (header is row 0 conceptually; first data = 1)
    asset_tag: Optional[str]
    errors: list[str] = field(default_factory=list)


@dataclass
class ParsedRow:
    row_number: int
    asset_tag: str
    category: str
    location: str
    status: str
    application_id: Optional[int]
    notes: Optional[str]


@dataclass
class ImportResult:
    ok: bool
    imported_count: int
    row_errors: list[RowError]
    missing_columns: list[str]
    message: str


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def parse_and_validate(session: Session, content: str) -> tuple[list[ParsedRow], ImportResult]:
    if not content or not content.strip():
        return [], ImportResult(
            ok=False,
            imported_count=0,
            row_errors=[],
            missing_columns=list(REQUIRED_COLUMNS),
            message="CSV is empty",
        )

    reader = csv.DictReader(io.StringIO(content))
    if reader.fieldnames is None:
        return [], ImportResult(
            ok=False,
            imported_count=0,
            row_errors=[],
            missing_columns=list(REQUIRED_COLUMNS),
            message="CSV header row is missing",
        )

    headers = [h.strip() for h in reader.fieldnames if h is not None]
    header_set = set(headers)
    missing = [c for c in REQUIRED_COLUMNS if c not in header_set]
    if missing:
        return [], ImportResult(
            ok=False,
            imported_count=0,
            row_errors=[],
            missing_columns=missing,
            message=f"Missing required columns: {', '.join(missing)}",
        )

    existing_tags = {
        tag for tag in session.exec(select(Asset.asset_tag)).all() if tag is not None
    }
    app_ids = {app_id for app_id in session.exec(select(Application.id)).all() if app_id is not None}

    parsed: list[ParsedRow] = []
    row_errors: list[RowError] = []
    seen_in_file: dict[str, int] = {}

    for index, raw in enumerate(reader, start=1):
        errors: list[str] = []
        tag = (raw.get("asset_tag") or "").strip()
        category = (raw.get("category") or "").strip()
        location = (raw.get("location") or "").strip()
        status = (raw.get("status") or "").strip()
        app_raw = (raw.get("application_id") or "").strip() if "application_id" in header_set else ""
        notes_raw = (raw.get("notes") or "").strip() if "notes" in header_set else ""

        if not tag:
            errors.append("asset_tag is required")
        if not category:
            errors.append("category is required")
        elif category not in VALID_CATEGORIES:
            errors.append(
                f"invalid category '{category}'; expected one of {sorted(VALID_CATEGORIES)}"
            )
        if not location:
            errors.append("location is required")
        if not status:
            errors.append("status is required")
        elif status not in VALID_STATUSES:
            errors.append(
                f"invalid status '{status}'; expected one of {sorted(VALID_STATUSES)}"
            )

        application_id: Optional[int] = None
        if app_raw:
            try:
                application_id = int(app_raw)
            except ValueError:
                errors.append(f"application_id must be an integer, got '{app_raw}'")
            else:
                if application_id not in app_ids:
                    errors.append(f"unknown application_id {application_id}")

        if tag:
            if tag in existing_tags:
                errors.append(f"duplicate asset_tag already in database: {tag}")
            if tag in seen_in_file:
                errors.append(
                    f"duplicate asset_tag in file (also on row {seen_in_file[tag]}): {tag}"
                )
            else:
                seen_in_file[tag] = index

        if errors:
            row_errors.append(RowError(row_number=index, asset_tag=tag or None, errors=errors))
            continue

        parsed.append(
            ParsedRow(
                row_number=index,
                asset_tag=tag,
                category=category,
                location=location,
                status=status,
                application_id=application_id,
                notes=notes_raw or None,
            )
        )

    if row_errors:
        return [], ImportResult(
            ok=False,
            imported_count=0,
            row_errors=row_errors,
            missing_columns=[],
            message=(
                f"{len(row_errors)} row(s) failed validation; "
                "no records were imported (existing inventory unchanged)"
            ),
        )

    if not parsed:
        return [], ImportResult(
            ok=False,
            imported_count=0,
            row_errors=[],
            missing_columns=[],
            message="CSV contains no data rows",
        )

    return parsed, ImportResult(
        ok=True,
        imported_count=0,
        row_errors=[],
        missing_columns=[],
        message="validated",
    )


def import_assets(session: Session, content: str) -> ImportResult:
    parsed, result = parse_and_validate(session, content)
    if not result.ok:
        return result

    now = _utcnow()
    for row in parsed:
        session.add(
            Asset(
                asset_tag=row.asset_tag,
                category=AssetCategory(row.category),
                location=row.location,
                status=AssetStatus(row.status),
                application_id=row.application_id,
                notes=row.notes,
                created_at=now,
            )
        )
    session.commit()
    return ImportResult(
        ok=True,
        imported_count=len(parsed),
        row_errors=[],
        missing_columns=[],
        message=f"Imported {len(parsed)} asset(s)",
    )
