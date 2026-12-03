"""Aggregated v1 router. New business routers are registered here."""

from __future__ import annotations

from fastapi import APIRouter

from api.routes.v1.ingestion import router as ingestion_router
from api.routes.v1.jobs import router as jobs_router
from api.routes.v1.meta import router as meta_router

router = APIRouter()
router.include_router(meta_router)
router.include_router(ingestion_router)
router.include_router(jobs_router)