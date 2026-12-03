"""FastAPI dependency providers. State is owned by the app factory/lifespan."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request

from src.config.settings import Settings
from src.graph.client import Neo4jClient
from src.ingestion.pipelines.metadata_pipeline import MetadataIngestionPipeline
from src.services.health import HealthService


def get_app_settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def get_health_service(request: Request) -> HealthService:
    service: HealthService = request.app.state.health_service
    return service


def get_neo4j_client(request: Request) -> Neo4jClient:
    client: Neo4jClient = request.app.state.neo4j
    return client


def get_metadata_pipeline(request: Request) -> MetadataIngestionPipeline:
    # Cheap construction (thin repositories); the connector is created only
    # in the execution path, which runs out-of-process.
    return MetadataIngestionPipeline(request.app.state.neo4j, request.app.state.settings)


SettingsDep = Annotated[Settings, Depends(get_app_settings)]
HealthServiceDep = Annotated[HealthService, Depends(get_health_service)]
Neo4jDep = Annotated[Neo4jClient, Depends(get_neo4j_client)]
MetadataPipelineDep = Annotated[MetadataIngestionPipeline, Depends(get_metadata_pipeline)]