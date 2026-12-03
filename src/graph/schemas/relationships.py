"""Relationship types (SYSTEM_STRUCTURE §9 + documented extensions)."""

from __future__ import annotations

from enum import Enum


class RelationshipType(str, Enum):
    AUTHORED = "AUTHORED"
    CITES = "CITES"
    AFFILIATED_WITH = "AFFILIATED_WITH"
    BELONGS_TO = "BELONGS_TO"
    MENTIONS = "MENTIONS"
    USES_METHOD = "USES_METHOD"
    USES_DATASET = "USES_DATASET"
    RELATED_TO = "RELATED_TO"
    PART_OF = "PART_OF"  