"""Ingestion request contracts."""

from __future__ import annotations

from pydantic import BaseModel, Field, model_validator


class OpenAlexIngestionRequest(BaseModel):
    query: str = Field(min_length=1, max_length=500)
    max_results: int = Field(default=25, ge=1, le=200)
    from_year: int | None = Field(default=None, ge=1500, le=2100)
    to_year: int | None = Field(default=None, ge=1500, le=2100)

    @model_validator(mode="after")
    def _years_ordered(self) -> "OpenAlexIngestionRequest":
        if self.from_year is not None and self.to_year is not None and self.from_year > self.to_year:
            raise ValueError("from_year must be <= to_year")
        return self


class EmbeddingJobRequest(BaseModel):
    limit: int = Field(default=50, ge=1, le=500)
    force: bool = False
    paper_ids: list[str] | None = Field(default=None, max_length=100)