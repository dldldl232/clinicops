"""CSV inventory import validation tests."""

from __future__ import annotations

import uuid
from io import BytesIO

from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.db import engine
from app.models import Asset


def _upload(client: TestClient, headers: dict, csv_text: str):
    return client.post(
        "/assets/import",
        headers=headers,
        files={"file": ("inventory.csv", BytesIO(csv_text.encode("utf-8")), "text/csv")},
    )


def test_import_rejects_missing_columns(client: TestClient, it_staff: dict) -> None:
    resp = _upload(client, it_staff["headers"], "asset_tag,location\nCO-X-001,Lab\n")
    assert resp.status_code == 400
    body = resp.json()
    assert body["ok"] is False
    assert "category" in body["missing_columns"]
    assert "status" in body["missing_columns"]


def test_import_rejects_duplicates_without_corrupting(
    client: TestClient,
    it_staff: dict,
) -> None:
    with Session(engine) as session:
        before = session.exec(select(Asset)).all()
        before_count = len(before)
        existing_tag = before[0].asset_tag

    csv_text = (
        "asset_tag,category,location,status\n"
        f"{existing_tag},workstation,Lab A,active\n"
        "CO-NEW-9001,scanner,Lab B,active\n"
    )
    resp = _upload(client, it_staff["headers"], csv_text)
    assert resp.status_code == 400
    body = resp.json()
    assert body["imported_count"] == 0
    assert any("duplicate" in err for row in body["row_errors"] for err in row["errors"])

    with Session(engine) as session:
        after_count = len(session.exec(select(Asset)).all())
        assert after_count == before_count
        assert session.exec(select(Asset).where(Asset.asset_tag == "CO-NEW-9001")).first() is None


def test_import_rejects_invalid_category_and_keeps_db(
    client: TestClient,
    it_staff: dict,
) -> None:
    csv_text = (
        "asset_tag,category,location,status\n"
        "CO-NEW-9002,toaster,Lab B,active\n"
    )
    resp = _upload(client, it_staff["headers"], csv_text)
    assert resp.status_code == 400
    assert any("invalid category" in e for e in resp.json()["row_errors"][0]["errors"])
    with Session(engine) as session:
        assert session.exec(select(Asset).where(Asset.asset_tag == "CO-NEW-9002")).first() is None


def test_import_success_all_or_nothing(client: TestClient, it_staff: dict) -> None:
    suffix = uuid.uuid4().hex[:8].upper()
    tag1 = f"CO-NEW-{suffix}-A"
    tag2 = f"CO-NEW-{suffix}-B"
    csv_text = (
        "asset_tag,category,location,status,application_id,notes\n"
        f"{tag1},workstation,Import Bay,awaiting_review,1,fresh import\n"
        f"{tag2},scanner,Import Bay,active,1,\n"
    )
    resp = _upload(client, it_staff["headers"], csv_text)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["ok"] is True
    assert body["imported_count"] == 2
    with Session(engine) as session:
        a1 = session.exec(select(Asset).where(Asset.asset_tag == tag1)).one()
        assert str(a1.status.value if hasattr(a1.status, "value") else a1.status) == "awaiting_review"
        assert a1.notes == "fresh import"


def test_requester_cannot_import(client: TestClient, requester_a: dict) -> None:
    resp = _upload(
        client,
        requester_a["headers"],
        "asset_tag,category,location,status\nCO-NEW-9999,workstation,Lab,active\n",
    )
    assert resp.status_code == 403
