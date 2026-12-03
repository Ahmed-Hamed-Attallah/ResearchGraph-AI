"""Business-rule validation on top of Pydantic type validation."""

from __future__ import annotations

from src.schemas.paper import PaperRecord


def validate_paper(record: PaperRecord) -> bool:
    if not record.title.strip():
        return False
    if record.publication_year is not None and not (1500 <= record.publication_year <= 2100):
        return False
    if not record.id.startswith("openalex:W"):
        return False
    return True