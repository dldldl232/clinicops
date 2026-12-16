"""Inventory HTTP routes."""

from __future__ import annotations

from fastapi import APIRouter, File, UploadFile, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.deps import SessionDep, StaffUser
from app.inventory.csv_import import import_assets

router = APIRouter(tags=["inventory"])


class RowErrorOut(BaseModel):
    row_number: int
    asset_tag: str | None
    errors: list[str]


class ImportResponse(BaseModel):
    ok: bool
    imported_count: int
    message: str
    missing_columns: list[str]
    row_errors: list[RowErrorOut]


@router.post("/assets/import", response_model=ImportResponse)
async def import_asset_csv(
    session: SessionDep,
    _: StaffUser,
    file: UploadFile = File(..., description="CSV inventory file"),
) -> JSONResponse:
    raw = await file.read()
    try:
        content = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        body = ImportResponse(
            ok=False,
            imported_count=0,
            message="File must be UTF-8 encoded CSV",
            missing_columns=[],
            row_errors=[],
        )
        return JSONResponse(status_code=status.HTTP_400_BAD_REQUEST, content=body.model_dump())

    result = import_assets(session, content)
    body = ImportResponse(
        ok=result.ok,
        imported_count=result.imported_count,
        message=result.message,
        missing_columns=result.missing_columns,
        row_errors=[
            RowErrorOut(row_number=e.row_number, asset_tag=e.asset_tag, errors=e.errors)
            for e in result.row_errors
        ],
    )
    code = status.HTTP_200_OK if result.ok else status.HTTP_400_BAD_REQUEST
    return JSONResponse(status_code=code, content=body.model_dump())
