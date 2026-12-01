"""Aggregated v1 router. New business routers are registered here."""

from __future__ import annotations

from fastapi import APIRouter

from api.routes.v1.meta import router as meta_router

router = APIRouter()
router.include_router(meta_router)