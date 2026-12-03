"""Durable ingestion CLI (the seed of the M9 worker loop).

    python -m src.cli.ingest submit --query "graph neural networks" --max-results 50
    python -m src.cli.ingest embed --limit 50 [--force]
    python -m src.cli.ingest run-next        # dispatches by job kind
    python -m src.cli.ingest status --job-id <id>
"""

from __future__ import annotations

import argparse
import json

import anyio

from src.config import get_settings
from src.graph.client import Neo4jClient
from src.ingestion.pipelines.dispatcher import PipelineDispatcher
from src.ingestion.pipelines.embedding_pipeline import EmbeddingPipeline
from src.ingestion.pipelines.metadata_pipeline import MetadataIngestionPipeline
from src.schemas.ingestion import EmbeddingJobRequest, OpenAlexIngestionRequest


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="researchgraph-ingest")
    sub = parser.add_subparsers(dest="command", required=True)

    submit = sub.add_parser("submit", help="Create a QUEUED OpenAlex ingestion job")
    submit.add_argument("--query", required=True)
    submit.add_argument("--max-results", type=int, default=25)
    submit.add_argument("--from-year", type=int, default=None)
    submit.add_argument("--to-year", type=int, default=None)

    embed = sub.add_parser("embed", help="Create a QUEUED chunking+embedding job")
    embed.add_argument("--limit", type=int, default=50)
    embed.add_argument("--force", action="store_true")

    sub.add_parser("run-next", help="Claim and execute one QUEUED job (any kind)")

    status = sub.add_parser("status", help="Show a job record")
    status.add_argument("--job-id", required=True)
    return parser


async def _run(args: argparse.Namespace) -> int:
    settings = get_settings()
    client = Neo4jClient(
        settings.neo4j, max_concurrency=settings.concurrency.max_concurrent_neo4j_requests
    )
    try:
        if args.command == "submit":
            pipeline = MetadataIngestionPipeline(client, settings)
            job = await pipeline.submit_job(
                OpenAlexIngestionRequest(
                    query=args.query,
                    max_results=args.max_results,
                    from_year=args.from_year,
                    to_year=args.to_year,
                )
            )
            print(json.dumps(job.model_dump(), indent=2))
        elif args.command == "embed":
            pipeline = EmbeddingPipeline(client, settings)
            job = await pipeline.submit_job(EmbeddingJobRequest(limit=args.limit, force=args.force))
            print(json.dumps(job.model_dump(), indent=2))
        elif args.command == "run-next":
            job = await PipelineDispatcher(client, settings).run_next()
            if job is None:
                print("no queued jobs")
            else:
                print(json.dumps(job.model_dump(), indent=2))
                return 0 if job.state.value == "COMPLETED" else 1
        elif args.command == "status":
            job = await MetadataIngestionPipeline(client, settings).get_job(args.job_id)
            if job is None:
                print("job not found")
                return 1
            print(json.dumps(job.model_dump(), indent=2))
        return 0
    finally:
        await client.close()


def main(argv: list[str] | None = None) -> None:
    args = _parser().parse_args(argv)
    raise SystemExit(anyio.run(_run, args))


if __name__ == "__main__":
    main()