"""Node labels (SYSTEM_STRUCTURE §9). Static constants — never interpolate
labels from user input or LLM output into Cypher.
"""

from __future__ import annotations

from enum import Enum


class NodeLabel(str, Enum):
    PAPER = "Paper"
    AUTHOR = "Author"
    INSTITUTION = "Institution"
    RESEARCH_FIELD = "ResearchField"
    CONCEPT = "Concept"
    METHODOLOGY = "Methodology"
    DATASET = "Dataset"
    PUBLICATION = "Publication"
    CHUNK = "Chunk"
    JOB = "Job"
    MIGRATION = "Migration"