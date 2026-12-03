"""Raw source payload persistence (data/raw/openalex/<job_id>/page-NNNN.json).

Free-tier note: hosted disks are ephemeral; raw storage is best-effort
provenance for local/self-hosted runs, not a durable archive.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import anyio


class RawStorage:
    def __init__(self, base_dir: Path) -> None:
        self._base_dir = base_dir

    async def save_page(self, job_id: str, page_number: int, payload: list[dict[str, Any]]) -> Path:
        directory = anyio.Path(self._base_dir) / "openalex" / job_id
        await directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"page-{page_number:04d}.json"
        await path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        return Path(path)