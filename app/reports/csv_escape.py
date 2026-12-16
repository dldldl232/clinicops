"""Spreadsheet-formula prefix escaping for CSV export cells."""

from __future__ import annotations

import csv
import io
from typing import Any, Iterable

# Excel/Sheets formula injection prefixes (including tab / CR).
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def escape_cell(value: Any) -> str:
    text = "" if value is None else str(value)
    # Also treat leading whitespace before a formula prefix as unsafe
    # (Sheets/Excel may trim and still evaluate).
    probe = text.lstrip(" \t\r\n")
    if text.startswith(_FORMULA_PREFIXES) or probe.startswith(_FORMULA_PREFIXES):
        return "'" + text
    return text


def rows_to_csv(headers: list[str], rows: Iterable[Iterable[Any]]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow([escape_cell(h) for h in headers])
    for row in rows:
        writer.writerow([escape_cell(cell) for cell in row])
    return buffer.getvalue()
