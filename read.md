You should build **ResearchGraph-AI in dependency order**, not simply create every folder and start filling it randomly.

The correct approach is to establish the project foundation first, then implement the core infrastructure, data layer, GraphRAG pipeline, intelligence layer, API, frontend, and finally deployment.

I recommend dividing the work into **15 phases**. Each phase should have a clear deliverable and pass its tests before you move to the next one.

# **ResearchGraph-AI — Development Roadmap**

## **Development sequence**

1. **Phase 0 — Project initialization**

   Repository, directory structure, Git, environment, dependencies.
2. **Phase 1 — Configuration**

   `.env`, settings management, environment validation, application constants.
3. **Phase 2 — Core foundation**

   Exceptions, logging, security, lifecycle, shared utilities.
4. **Phase 3 — Database and graph infrastructure**

   Neo4j connection, schemas, repositories, indexes, migrations.
5. **Phase 4 — Data ingestion**

   OpenAlex, arXiv, Crossref connectors, parsers, ingestion pipelines.
6. **Phase 5 — Preprocessing and knowledge extraction**

   Cleaning, normalization, chunking, entities, relationships, resolution.
7. **Phase 6 — Embedding infrastructure**

   Multilingual embedding models, embedding generation, vector indexing.
8. **Phase 7 — Graph construction**

   Build the research knowledge graph and validate its relationships.
9. **Phase 8 — Retrieval system**

   Vector, keyword, graph, hybrid retrieval, fusion, reranking.
10. **Phase 9 — Query Intelligence Engine**

    Understand Arabic/English questions, identify intent, generate structured retrieval plans.
11. **Phase 10 — Generation Engine**

    LLM providers, prompts, evidence-based answers, citations, validation, fallback.
12. **Phase 11 — Application services and orchestration**

    Research services, concurrency, queues, workers, cancellation, streaming.
13. **Phase 12 — FastAPI backend**

    Routes, dependencies, middleware, authentication, API schemas.
14. **Phase 13 — React frontend**

    Chat, paper discovery, graph explorer, research workspace, analytics.
15. **Phase 14 — Testing, evaluation and optimization**

    Unit, integration, E2E, retrieval quality, concurrency, security.
16. **Phase 15 — Deployment and documentation**

    Docker, Render, Neo4j AuraDB, CI/CD, monitoring, final documentation.

# **Detailed implementation order**

## **Phase 0 — Project initialization**

Start at the repository root.

```
mkdir ResearchGraph-AI
cd ResearchGraph-AI

git init

mkdir -p src api frontend tests data docs scripts infrastructure
```

Create the initial files:

```
ResearchGraph-AI/
├── .env
├── .env.example
├── .gitignore
├── .dockerignore
├── pyproject.toml
├── README.md
├── Dockerfile
├── docker-compose.yml
├── Makefile
├── LICENSE
├── main.py
├── src/
├── api/
├── frontend/
├── tests/
├── data/
├── docs/
├── scripts/
└── infrastructure/
```

Also create your GitHub repository and initial development branch.

**Deliverable:** Clean repository with the agreed structure and Git initialized.

## **Phase 1 — Configuration**

This should be the first actual Python implementation phase.

Recommended structure:

```
src/config/
├── __init__.py
├── settings.py
├── environments.py
├── logging.py
├── database.py
├── llm.py
├── embeddings.py
├── retrieval.py
├── ingestion.py
├── security.py
└── constants.py
```

Implement:

1. Centralized settings using Pydantic Settings.
2. `.env` loading.
3. Development, testing and production environments.
4. Neo4j configuration.
5. LLM provider configuration.
6. Embedding configuration.
7. Retrieval configuration.
8. Security configuration.
9. Application-wide constants.
10. Validation of missing or invalid environment variables.

Your `.env` should cover these categories:

| Category         | Example variables                                 |
| ---------------- | ------------------------------------------------- |
| Application      | `APP_NAME`, `APP_ENV`, `DEBUG`                    |
| Server           | `HOST`, `PORT`, `API_V1_PREFIX`                   |
| Database         | `NEO4J_URI`, `NEO4J_USERNAME`, `NEO4J_PASSWORD`   |
| LLM              | `LLM_PROVIDER`, `GROQ_API_KEY`, `OLLAMA_BASE_URL` |
| Embeddings       | `EMBEDDING_MODEL`, `EMBEDDING_DEVICE`             |
| Retrieval        | `TOP_K`, `GRAPH_MAX_DEPTH`, `RERANKER_ENABLED`    |
| Security         | `SECRET_KEY`, `ACCESS_TOKEN_EXPIRE_MINUTES`       |
| Concurrency      | `MAX_CONCURRENT_REQUESTS`, `REQUEST_TIMEOUT`      |
| External sources | `OPENALEX_EMAIL`, API configuration               |

Do not put actual secrets in `.env.example`. Keep `.env` out of Git.

## **Phase 2 — Core foundation**

```
src/core/
├── __init__.py
├── exceptions/
│   ├── __init__.py
│   ├── base.py
│   ├── database.py
│   ├── ingestion.py
│   ├── retrieval.py
│   └── generation.py
├── logging/
│   ├── __init__.py
│   └── logger.py
├── security/
│   ├── __init__.py
│   ├── encryption.py
│   ├── tokens.py
│   └── permissions.py
├── lifecycle/
│   ├── __init__.py
│   ├── lifespan.py
│   └── factory.py
└── constants/
    ├── __init__.py
    └── application.py
```

Implement the shared foundation:

- Custom exception hierarchy.
- Structured logging.
- Application startup and shutdown.
- Resource lifecycle management.
- Security utilities.
- Shared application constants.

**Important:** Do not create database connections inside individual API requests. Manage shared connections through the application lifecycle.

## **Phase 3 — Database and graph infrastructure**

```
src/graph/
├── __init__.py
├── client.py
├── connection.py
├── schemas/
├── repositories/
├── queries/
└── migrations/
```

Implement:

1. Neo4j asynchronous driver.
2. Connection pool configuration.
3. Connection health checks.
4. Database repositories.
5. Node and relationship schemas.
6. Parameterized Cypher query templates.
7. Indexes and constraints.
8. Database migrations.

Start with a small graph schema:

```
Paper
Author
Institution
ResearchField
Concept
Methodology
Dataset
Publication
```

Define relationships such as:

```
(:Author)-[:AUTHORED]->(:Paper)
(:Paper)-[:CITES]->(:Paper)
(:Paper)-[:USES_METHOD]->(:Methodology)
(:Paper)-[:USES_DATASET]->(:Dataset)
(:Paper)-[:BELONGS_TO]->(:ResearchField)
(:Paper)-[:MENTIONS]->(:Concept)
(:Author)-[:AFFILIATED_WITH]->(:Institution)
```

Do not start building retrieval before you can reliably store and retrieve graph data.

## **Phase 4 — Data ingestion**

```
src/ingestion/
├── __init__.py
├── connectors/
│   ├── openalex.py
│   ├── arxiv.py
│   └── crossref.py
├── parsers/
│   ├── pdf_parser.py
│   ├── json_parser.py
│   └── metadata_parser.py
└── pipelines/
    ├── ingestion_pipeline.py
    ├── metadata_pipeline.py
    └── fulltext_pipeline.py
```

Build connectors individually.

Recommended initial order:

1. OpenAlex — research papers, authors, institutions, citations.
2. arXiv — scientific papers and metadata.
3. Crossref — DOI and publication metadata.
4. PDF parser — full-text extraction.

Implement deduplication and ingestion manifests from the beginning. You do not want to ingest the same paper repeatedly.

## **Phase 5 — Preprocessing and knowledge extraction**

```
src/preprocessing/
├── cleaning.py
├── normalization.py
├── language_detection.py
└── validation.py

src/chunking/
├── chunker.py
├── strategies.py
└── quality_gate.py

src/extraction/
├── entity_extractor.py
├── relationship_extractor.py
└── metadata_extractor.py

src/resolution/
├── entity_resolution.py
├── author_resolution.py
└── paper_resolution.py
```

Pipeline:

**Raw research documents**

**Cleaning and normalization**

**Language detection and validation**

**Semantic chunking and quality gate**

**Entity and relationship extraction**

**Entity resolution and deduplication**

**Validated knowledge units**

Do not embed poor-quality chunks or create graph relationships from unvalidated extraction results.

## **Phase 6 — Embedding infrastructure**

```
src/embeddings/
├── __init__.py
├── base.py
├── model_manager.py
├── embedding_generator.py
├── text_embeddings.py
├── query_embeddings.py
└── vector_index.py
```

Implement:

- Multilingual embedding model.
- Model loading and lifecycle.
- Batch embedding.
- Query and document embedding.
- Vector dimension validation.
- Vector index integration.
- Caching where appropriate.

Start by benchmarking `intfloat/multilingual-e5-base` against a smaller alternative.

Remember:

- Query input uses the `query:` prefix.
- Document input uses the `passage:` prefix.

Do not assume the embedding model is good enough just because it supports Arabic and English. Evaluate retrieval quality.

## **Phase 7 — Graph construction**

Implement the process that converts validated extracted data into Neo4j nodes and relationships.

```
src/graph/
├── builders/
│   ├── paper_builder.py
│   ├── author_builder.py
│   ├── concept_builder.py
│   └── relationship_builder.py
└── validators/
    ├── graph_validator.py
    └── integrity_validator.py
```

The objective is to support:

- Node upserts.
- Relationship upserts.
- Deduplication.
- Graph integrity validation.
- Rebuilding and updating graph indexes.

## **Phase 8 — Retrieval system**

```
src/retrieval/
├── vector/
├── keyword/
├── graph/
├── hybrid/
├── fusion/
├── reranking/
└── context/
```

Implement in this order:

1. Vector retrieval.
2. Keyword retrieval.
3. Graph retrieval.
4. Hybrid retrieval.
5. Result fusion (for example, Reciprocal Rank Fusion).
6. Reranking.
7. Context construction.
8. Evidence validation.

At this stage, you should be able to submit a manually written query and retrieve relevant scientific evidence without an LLM query planner.

That is an important milestone.

## **Phase 9 — Query Intelligence Engine**

```
src/services/query_intelligence/
├── language/
├── normalization/
├── understanding/
├── intent/
├── entities/
├── translation/
├── expansion/
├── decomposition/
├── planning/
└── validation/
```

Build the pipeline:

```
User Question
    ↓
Language Detection
    ↓
Query Normalization
    ↓
Intent Classification
    ↓
Entity Extraction and Linking
    ↓
Ambiguity Detection
    ↓
Query Decomposition
    ↓
Retrieval Planning
    ↓
Structured Plan Validation
    ↓
Retrieval Engine
```

The LLM must return a structured retrieval plan validated by Pydantic.

Never execute arbitrary Cypher generated by the LLM. Your application should translate the approved plan into parameterized queries.

## **Phase 10 — Generation Engine**

```
src/services/generation/
├── providers/
│   ├── base.py
│   ├── ollama.py
│   ├── groq.py
│   └── provider_manager.py
├── prompts/
├── answers/
├── citations/
├── formatting/
└── fallback/
```

Implement:

- Provider abstraction.
- Local Ollama support.
- Optional external API providers.
- Provider selection and fallback.
- Evidence-grounded generation.
- Citation generation and validation.
- Arabic and English response formatting.
- Token and latency tracking.

A generated answer must be tied to retrieved evidence. If the evidence is insufficient, the system should say so rather than inventing an answer.

## **Phase 11 — Application services and orchestration**

This phase connects the separate components.

```
src/services/
├── orchestration/
│   ├── request_manager.py
│   ├── concurrency_controller.py
│   ├── connection_manager.py
│   ├── queue_manager.py
│   ├── worker_manager.py
│   ├── retry_manager.py
│   ├── timeout_manager.py
│   ├── cancellation.py
│   └── streaming.py
├── research/
│   ├── discovery/
│   ├── summarization/
│   ├── comparison/
│   ├── citation_analysis/
│   ├── author_intelligence/
│   ├── trends/
│   └── gap_analysis/
└── evaluation/
```

This is where you build the actual request execution workflow:

```
Request
  ↓
Query Intelligence
  ↓
Retrieval Plan
  ↓
GraphRAG Retrieval
  ↓
Evidence Validation
  ↓
Answer Generation
  ↓
Citation Validation
  ↓
Response
```

Also implement bounded concurrency, timeouts, cancellation, and SSE streaming.

Do not treat `async` as unlimited concurrency. Protect your database, embedding model, LLM provider, and external APIs with separate concurrency limits.

## **Phase 12 — FastAPI backend**

```
api/
├── __init__.py
├── router.py
├── dependencies/
├── middleware/
└── routes/
    └── v1/
        ├── chat.py
        ├── papers.py
        ├── authors.py
        ├── graph.py
        ├── research.py
        ├── analytics.py
        ├── ingestion.py
        └── jobs.py
```

Build routes only after the underlying services work.

Your endpoints should coordinate services, not contain business logic.

The root `main.py` should expose the application, while the application factory and lifespan logic belong in `src/core/lifecycle/`.

## **Phase 13 — React frontend**

```
frontend/
├── src/
│   ├── app/
│   ├── components/
│   ├── features/
│   │   ├── chat/
│   │   ├── graph/
│   │   ├── papers/
│   │   ├── authors/
│   │   ├── research/
│   │   └── analytics/
│   ├── hooks/
│   ├── services/
│   ├── types/
│   └── utils/
├── public/
├── tests/
├── package.json
└── ...
```

Build the frontend in this order:

1. Application layout and navigation.
2. Authentication and user settings.
3. Research chat interface.
4. Paper discovery.
5. Paper details.
6. Knowledge graph explorer.
7. Author profiles.
8. Research comparison.
9. Analytics and trends.
10. Saved research workspace.

Make the UI bilingual and support right-to-left Arabic layouts.

## **Phase 14 — Testing and evaluation**

Use a proper test hierarchy:

```
tests/
├── unit/
├── integration/
├── api/
├── e2e/
├── concurrency/
└── evaluation/
```

Test each phase as you build it. Do not postpone all testing until the end.

Your evaluation should measure:

| Area        | Metrics                                |
| ----------- | -------------------------------------- |
| Retrieval   | Recall\@K, Precision\@K, MRR, nDCG     |
| Generation  | Faithfulness, answer relevance         |
| Citations   | Citation precision, citation coverage  |
| Graph       | Entity accuracy, relationship accuracy |
| Performance | P50, P95, P99 latency                  |
| Concurrency | Throughput, error rate, timeout rate   |
| Reliability | Recovery, retries, job completion rate |

Create a fixed evaluation dataset of Arabic and English research questions, expected papers, and supporting evidence.

## **Phase 15 — Deployment and documentation**

Implement:

- Docker image.
- Docker Compose for local development.
- Render deployment.
- Neo4j AuraDB Free integration.
- GitHub Actions CI/CD.
- Environment-specific configuration.
- Health checks.
- Logging and monitoring.
- Deployment and recovery documentation.

Remember that free deployment resources have hard limits. A good architecture helps manage load; it does not guarantee unlimited concurrent users.

# **Important: How to organize your development work**

I recommend using this rule for every phase:

## **Phase completion workflow**

1. **Design:** Define the purpose, interfaces, dependencies and expected behavior.
2. **Structure:** Create the required directories and files.
3. **Implementation:** Implement one module at a time.
4. **Unit tests:** Test individual modules.
5. **Integration tests:** Verify connections to other modules.
6. **Documentation:** Update architecture and implementation documentation.
7. **Git:** Commit the completed phase.
8. **Gate:** Confirm all acceptance criteria before proceeding.

# **Recommended project-level rules**

I would enforce these rules from day one:

1. `src/` contains the Python application and domain logic.
2. `api/` contains only the HTTP delivery layer.
3. `frontend/` contains the React application.
4. `tests/` stays at the repository root.
5. `pyproject.toml` stays at the repository root.
6. `main.py` stays at the repository root.
7. Every external dependency must have an abstraction where it makes sense.
8. All configurations must come from centralized settings.
9. Every important module must have tests.
10. No arbitrary Cypher execution from LLM output.
11. No unbounded concurrency or unbounded background queues.
12. Do not introduce microservices before the modular monolith requires them.

# **Your first implementation milestone**

Do not start by creating all 15 phases' code. Start with the following:

**Phase 0–2 checklist**

0/11 completed

Initialize the repository and Git

Create the complete agreed directory structure

Create .env and .env.example

Create and configure pyproject.toml

Implement src/config/settings.py

Implement configuration validation

Implement src/core/exceptions/

Implement structured logging

Implement application lifecycle

Create root main.py

Run initial configuration and startup tests

**My recommendation:** We should complete Phase 0, Phase 1, and Phase 2 first, including tests. Then move to Neo4j infrastructure. This prevents configuration and dependency problems from spreading across the entire project.

One architectural decision worth keeping: although the roadmap has many phases, implement this as a **modular monolith**, not a collection of independently deployed services. That is the right starting point for your zero-cost deployment target.