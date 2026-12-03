"""Normalized paper metadata records (source-agnostic, provenance-carrying)."""

from __future__ import annotations

from pydantic import BaseModel, Field


class InstitutionRef(BaseModel):
    id: str
    name: str
    ror: str | None = None
    country_code: str | None = None


class AuthorRef(BaseModel):
    id: str
    name: str
    orcid: str | None = None


class AuthorshipRecord(BaseModel):
    author: AuthorRef
    institutions: list[InstitutionRef] = Field(default_factory=list)
    position: str | None = None  # "first" | "middle" | "last" (OpenAlex)


class ConceptRef(BaseModel):
    id: str
    name: str
    level: int | None = None
    score: float | None = None


class FieldRef(BaseModel):
    id: str
    name: str


class PaperRecord(BaseModel):
    id: str  # stable prefixed identifier, e.g. "openalex:W2741809807"
    source: str = "openalex"
    source_url: str | None = None
    title: str
    abstract: str | None = None
    doi: str | None = None
    publication_year: int | None = None
    publication_date: str | None = None
    language: str | None = None
    cited_by_count: int | None = None
    venue_id: str | None = None
    venue_name: str | None = None
    authors: list[AuthorshipRecord] = Field(default_factory=list)
    concepts: list[ConceptRef] = Field(default_factory=list)
    field: FieldRef | None = None
    references: list[str] = Field(default_factory=list)  # prefixed paper ids