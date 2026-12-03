<div align="center">

# ResearchGraph‑AI

**Multilingual GraphRAG research intelligence — evidence before generation.**

Ask scientific questions in **Arabic or English**, retrieve through **vector + keyword + graph** channels over a Neo4j knowledge graph, and receive answers whose every citation resolves to a real retrieved passage.

[![Version](https://img.shields.io/badge/version-0.1.0-7C3AED)](#)
[![Python](https://img.shields.io/badge/python-3.12-22D3EE)](#)
[![Node](https://img.shields.io/badge/node-LTS-A3E635)](#)
[![Neo4j](https://img.shields.io/badge/Neo4j-5.x-E879F9)](#)
[![License](https://img.shields.io/badge/license-MIT-FBBF24)](#)
[![Status](https://img.shields.io/badge/status-alpha%20%C2%B7%20verification%20debt-FB7185)](#-verification-status)

[Overview](#-overview) ·
[Architecture](#-architecture) ·
[Quickstart](#-quickstart) ·
[Configuration](#-configuration) ·
[API](#-api-reference) ·
[Frontend](#-frontend) ·
[Testing](#-testing--verification) ·
[Deployment](#-deployment) ·
[Roadmap](#-roadmap)

</div>

---

## 📑 Contents

1. [Overview](#-overview)
2. [Verification status](#-verification-status)
3. [Feature matrix](#-feature-matrix)
4. [Architecture](#-architecture)
5. [Repository layout](#-repository-layout)
6. [Technology stack](#-technology-stack)
7. [Quickstart](#-quickstart)
8. [Configuration](#-configuration)
9. [Knowledge graph & migrations](#-knowledge-graph--migrations)
10. [Retrieval, evidence & citation contract](#-retrieval-evidence--citation-contract)
11. [API reference](#-api-reference)
12. [CLI reference](#-cli-reference)
13. [Frontend](#-frontend)
14. [Testing & verification](#-testing--verification)
15. [Observability](#-observability)
16. [Security](#-security)
17. [Resource bounds](#-resource-bounds)
18. [Deployment](#-deployment)
19. [Evaluation plan](#-evaluation-plan)
20. [Troubleshooting](#-troubleshooting)
21. [Architecture decision log](#-architecture-decision-log)
22. [Contributing conventions](#-contributing-conventions)
23. [Roadmap](#-roadmap)
24. [Known follow-ups](#-known-follow-ups)
25. [Documents & license](#-documents--license)

---

## 🔭 Overview

Classic RAG retrieves isolated chunks and hopes the model behaves. ResearchGraph‑AI treats the literature as a **graph** — papers, authors, institutions, research fields, concepts, methodologies, datasets and citations — and retrieves along those relationships as well as through semantic and lexical channels.

Three properties are enforced structurally, not aspirationally:

| Property | How it is enforced |
|---|---|
| **Evidence before generation** | The LLM only ever sees a marker‑tagged context built from a validated `EvidencePackage`. No evidence → configurable refusal *without* calling a provider. |
| **Traceable citations** | Every `[S1]` marker is resolved through `SourceTracker` to a real `paper_id` / `chunk_id` / DOI. Invented markers are stripped and the answer is flagged. |
| **Bounded work** | Separate admission semaphores for DB, embeddings, LLM and external APIs; wall‑clock timeouts on every operation; capped traversal depth, node counts, page sizes and context tokens. |

**Who it is for:** students, researchers, research assistants, data scientists and literature reviewers who need to move beyond "find a paper" toward "understand the evidence, methods and relationships".

**What it is not:** an autonomous research agent, a guarantee of exhaustive literature coverage, or a system that executes model‑generated Cypher. See [`PROJECT_SCOPE.md`](PROJECT_SCOPE.md) §3.

---

## ✅ Verification status

> **Read this before trusting the build.** Honesty about execution state is part of the deliverable.

| Milestone | Scope | Verification |
|---|---|---|
| **M1** | Configuration layer (176 env vars → typed fields), production guards, secret masking | **Executed** — 16 tests green |
| **M2** | App factory, lifespan, structlog, request‑context & body‑limit middleware, error envelope, health, meta | **Executed** — 36 tests green (cumulative run incl. M1) |
| **M3** | Neo4j client, repositories, checksum‑guarded migrations, critical health probe | Desk‑checked ⚠️ |
| **M4** | OpenAlex connector, normalization, durable jobs, metadata pipeline, CLI, ingestion/jobs routes | Desk‑checked ⚠️ |
| **M5** | Chunking + quality gate, embeddings, vector index, chunk repository, embedding pipeline | Desk‑checked ⚠️ |
| **M6** | Hybrid retrieval, RRF, reranking, context budget, evidence package, retrieval route | Desk‑checked ⚠️ |
| **M7** | Provider adapters, fallback, prompts, citation validation, SSE chat | Desk‑checked ⚠️ |
| **M8** | Papers/graph read APIs + full React frontend ("Spectral Observatory") | Desk‑checked ⚠️ |
| **M9 / M10** | Worker + auth · evaluation + CI/CD + deployment | Not started |

The execution sandbox became unavailable after M2. Everything from M3 onward was written and reviewed against the relevant APIs but **not run**. Run the full verification suite below and treat any failure as a blocker before deployment.

```bash
# Backend — hermetic unit suite (no Neo4j, no Ollama, no network required)
pip install -e ".[dev]"
pytest -q

# Real-driver integration (requires local Neo4j + real credentials in .env)
RUN_NEO4J_TESTS=1 pytest -m integration -q

# Static analysis
ruff check . && ruff format --check .
mypy
bandit -c pyproject.toml -r src api
pip-audit

# Frontend
cd frontend && npm install
npm run test && npm run typecheck && npm run lint && npm run build
```

---

## 🧭 Feature matrix

### Implemented

| Area | Capability |
|---|---|
| **Ingestion** | OpenAlex connector (polite pool, cursor pagination, `select` payload trimming, spacing rate limiter, `Retry-After`‑aware retries), abstract reconstruction from inverted index, metadata validation, raw payload provenance storage |
| **Graph** | Parameterized `UNWIND` batch upserts for Paper / Author / Institution / Concept / ResearchField, `AUTHORED` · `AFFILIATED_WITH` · `MENTIONS` · `BELONGS_TO` · `CITES` edges, citation stubs, append‑only checksummed migrations |
| **Chunking** | Sentence‑packing semantic chunker with lexical‑cohesion break detection, recursive separator chunker, deterministic language‑agnostic quality gate, contiguous post‑gate indices, stale‑chunk pruning |
| **Embeddings** | Lazy `sentence-transformers` loader, `query:` / `passage:` prefixes, batching, normalization, dimension validation, bounded LRU cache, thread‑offloaded encode under semaphore, model provenance on every chunk |
| **Retrieval** | Neo4j vector index channel, Neo4j fulltext (Lucene/BM25‑style) channel with escaped + term‑capped queries, seed‑anchored bounded graph traversal, RRF and weighted‑score fusion, optional cross‑encoder reranking, token‑budgeted context |
| **Generation** | Shared provider interface, Ollama (`/api/chat`, NDJSON) and Groq (OpenAI‑compatible) HTTPX adapters — no SDKs, retry vs fallback separation, AR/EN system prompts, citation extraction/validation/stripping, insufficient‑evidence refusal |
| **Jobs** | Neo4j‑backed durable records, explicit state machine, kind‑based dispatcher, out‑of‑process execution (never `BackgroundTasks`) |
| **API** | Liveness/readiness, meta, ingestion submission, job status, retrieval, chat (JSON + SSE), paper search/detail, graph neighbourhood |
| **Frontend** | Chat with live SSE + citation chips + evidence rail, discovery with live search/filter/sort/bulk/saved views, steerable SVG graph observatory, collections CRUD with undo + drag reorder + export, analytics with bespoke SVG charts, ⌘K command palette, paper drawer, AR/EN + RTL, light/dark, motion toggle, offline demo corpus |
| **Platform** | Structured JSON/console logging with size rotation **and** age retention, request IDs end‑to‑end, uniform error envelope, body‑size enforcement (declared + chunked), CORS allowlist, production config guards |

### Planned (not yet implemented)

arXiv & Crossref connectors · PDF/HTML/XML parsing · full preprocessing (Lingua language detection, Arabic normalization) · GLiNER entity & relationship extraction · entity resolution · LLM‑assisted query planning (expansion, decomposition, ambiguity) · durable worker loop with leases & recovery · authentication, authorization, rate limiting · Prometheus metrics · evaluation harness · Docker/Compose · GitHub Actions CI/CD · author intelligence · comparison · literature review · gap analysis.

---

## 🏛 Architecture

**Style:** modular monolith. Root‑level `src/` (domain) and `api/` (delivery). **No `backend/` wrapper.** Routes stay thin; workflows live in services; all Cypher lives in repositories.

```mermaid
flowchart TB
  U([Researcher])
  subgraph FE["React · TypeScript · Vite"]
    CHAT[Research Chat]
    DISC[Discovery]
    GRAPH[Graph Observatory]
    COLL[Collections]
    AN[Analytics]
  end
  subgraph BE["FastAPI modular monolith"]
    API[Routes · Middleware · DI]
    subgraph SVC["Application services"]
      QI[Query Intelligence]
      RS[Retrieval Service]
      CS[Chat Orchestration]
      DS[Discovery / Graph Services]
    end
    subgraph RAG["GraphRAG engine"]
      V[Vector channel]
      K[Keyword channel]
      G[Graph channel]
      F[RRF fusion · rerank]
      E[Evidence + context]
    end
    GEN[Generation · citation validation]
    REPO[Repositories · parameterized Cypher]
  end
  subgraph DATA["Persistence"]
    NEO[(Neo4j)]
    RAW[Raw payload store]
  end
  subgraph EXT["External"]
    OLL[Ollama]
    GROQ[Groq]
    OA[OpenAlex]
  end
  U --> FE --> API --> SVC
  RS --> RAG
  V --> REPO
  K --> REPO
  G --> REPO
  REPO --> NEO
  RAG --> E --> GEN
  GEN --> OLL
  GEN --> GROQ
  CS --> GEN
  OA --> RAW --> REPO
```

### Interactive request flow

```mermaid
sequenceDiagram
  participant UI
  participant API
  participant QI as Query Intelligence
  participant RET as Hybrid Retrieval
  participant GEN as Generation
  participant VAL as Citation Validator
  UI->>API: POST /api/v1/chat {query, stream:true}
  API->>QI: detect language · intent · build plan
  QI->>RET: validated RetrievalPlan
  RET->>RET: vector ∥ keyword → seeds → graph
  RET->>RET: RRF → dedup → optional rerank
  RET-->>API: EvidencePackage (S1…Sn, budgeted context)
  API-->>UI: event: meta
  API->>GEN: prompt from evidence context
  GEN-->>UI: event: token (live deltas)
  GEN->>VAL: extract → resolve → strip invented
  VAL-->>UI: event: done (validated answer + citations)
```

### Ingestion & job lifecycle

```mermaid
flowchart LR
  A[POST /ingestion/*] --> B[(Job: SUBMITTED)]
  B --> C[(QUEUED)]
  C --> D[CLI / worker claims]
  D --> E[(RUNNING)]
  E --> F{Result}
  F -->|ok| G[(COMPLETED)]
  F -->|error| H[(FAILED)]
  H -.->|manual requeue| C
  E -.-> I[(RETRYING / CANCELLED)]
```

Interactive requests **never** execute ingestion. Submission persists a job and returns `202`; execution happens out of process via the CLI today and a dedicated worker at M9.

---

## 🗂 Repository layout

```text
ResearchGraph-AI/
├── .gitignore · .dockerignore · pyproject.toml · README.md
├── .env.example                      # committed template (never commit .env)
│
├── api/                              # delivery layer — thin routes only
│   ├── app.py                        # create_app() factory
│   ├── __main__.py                   # python -m api
│   ├── dependencies.py · errors.py · schemas.py
│   ├── middleware/                   # request_context.py · body_limit.py (pure ASGI)
│   └── routes/
│       ├── health.py                 # root-level probes
│       └── v1/                       # meta · ingestion · jobs · research · chat · papers · graph
│
├── src/
│   ├── config/                       # settings.py + 10 domain modules + constants
│   ├── core/                         # exceptions.py · logging.py · lifecycle.py
│   ├── schemas/                      # paper · chunk · query · retrieval · evidence · citation
│   │                                 # generation · ingestion · job · graph · pagination
│   ├── graph/
│   │   ├── client.py                 # bounded async Neo4j wrapper
│   │   ├── migrations.py             # append-only, checksum-guarded
│   │   ├── schemas/                  # nodes.py · relationships.py
│   │   └── repositories/             # base · schema · paper · author · institution
│   │                                 # concept · chunk · job
│   ├── ingestion/
│   │   ├── connectors/               # base.py · openalex.py
│   │   ├── validators/ · storage/
│   │   └── pipelines/                # metadata · embedding · dispatcher
│   ├── preprocessing/cleaning.py
│   ├── chunking/                     # base · semantic · recursive · strategies
│   │                                 # quality_gate · chunk_metadata · chunker
│   ├── embeddings/                   # model_manager · generator · cache · registry · vector_index
│   ├── retrieval/
│   │   ├── vector/ · keyword/ · graph/
│   │   ├── fusion/ · hybrid/ · reranking/
│   │   └── context/ · evidence/
│   ├── generation/
│   │   ├── providers/                # base · ollama · groq · provider_manager
│   │   ├── prompts/                  # system_prompts · prompt_builder
│   │   └── citation_extractor · citation_validator · answer_generator · response_formatter
│   ├── services/
│   │   ├── health.py · retrieval_service.py
│   │   ├── query_intelligence/       # language/ · intent/
│   │   ├── orchestration/            # research_chat_service.py
│   │   └── research/                 # discovery/ · graph_exploration_service.py
│   ├── utils/                        # async_utils.py · tokenization.py
│   └── cli/ingest.py
│
├── tests/
│   ├── conftest.py                   # hermetic: Neo4j pointed at an instantly-refusing port
│   ├── unit/{config,core,api,graph,ingestion,chunking,embeddings,retrieval,generation}/
│   └── integration/graph/            # opt-in via RUN_NEO4J_TESTS=1
│
└── frontend/
    ├── package.json · tsconfig.json · vite.config.ts · vitest.config.ts
    ├── tailwind.config.js · postcss.config.js · eslint.config.js · index.html
    ├── public/favicon.svg
    └── src/
        ├── app/                      # App · router · providers · layouts/MainLayout
        ├── components/               # ui.tsx · charts.tsx · PaperDrawer · CommandPalette
        ├── features/                 # chat/ · papers/ · graph/ · collections/ · analytics/
        ├── services/                 # api.ts · streaming.ts · backend.ts · demoEngine.ts
        ├── store/                    # ui.ts · data.ts
        ├── data/seed.ts              # 16-paper demo corpus
        ├── i18n/                     # index.ts · en.json · ar.json
        ├── styles/                   # globals.css · rtl.css
        └── types/api.ts
```

> The reference documents describe a deeper package split (`core/exceptions/`, `core/logging/`, `core/lifecycle/`, nested `services/`). The shipped code uses flat modules where the surface is still small; the split is deferred until module size warrants it. See the [decision log](#-architecture-decision-log).

---

## 🧰 Technology stack

### Backend runtime

| Package | Role |
|---|---|
| Python **3.12** | Language baseline |
| **FastAPI** + **Uvicorn** | HTTP delivery, validation, DI, ASGI serving |
| **Pydantic v2** + **pydantic-settings** | Schemas, env configuration, fail‑fast validation |
| **AnyIO** | Structured concurrency, timeouts, thread offload, memory streams |
| **HTTPX** | External APIs *and* LLM providers (no vendor SDKs) |
| **Tenacity** | Bounded retries with `Retry-After` support |
| **structlog** | Structured logging, contextvars, uniform stdlib routing |
| **neo4j 5.x** | Async driver, pooled sessions, managed transactions |
| **tzdata** | IANA timezone portability |

### Optional dependency groups

Install only what the current phase needs — heavy ML never lands in lightweight environments by default.

```bash
pip install -e ".[dev]"        # tests + lint + types + security audit
pip install -e ".[ml]"         # sentence-transformers · transformers · torch
pip install -e ".[auth]"       # python-jose · passlib · bcrypt (<4.1 for passlib compat)
pip install -e ".[nlp]"        # lingua · gliner · rapidfuzz
pip install -e ".[parsing]"    # pymupdf · beautifulsoup4 · lxml
pip install -e ".[retrieval]"  # rank-bm25 · scikit-learn (offline evaluation)
pip install -e ".[cli]"        # typer
pip install -e ".[metrics]"    # prometheus-client
```

On constrained machines install CPU wheels first:

```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -e ".[ml]"
```

### Frontend

| Package | Role |
|---|---|
| React 18.3 · TypeScript 5.7 · Vite 6 | UI, types, build |
| React Router 6 | Client routing |
| Tailwind CSS 3.4 | Styling (logical properties for RTL) |
| TanStack Query 5 | Server state |
| Zustand 5 | Client state + `localStorage` persistence |
| i18next / react-i18next | AR/EN, RTL/LTR |
| Vitest 2 + jsdom | Unit tests |
| **Bespoke SVG** | Graph renderer and charts (see ADR‑0005) |

### Infrastructure

Neo4j 5 (local Docker or AuraDB Free) · Ollama (`qwen2.5:3b`) · Groq (optional fallback) · OpenAlex.

---

## 🚀 Quickstart

### Prerequisites

| Requirement | Notes |
|---|---|
| Python 3.12 | `python3.12 --version` |
| Node.js LTS + npm | Frontend |
| Docker | Local Neo4j |
| Ollama | Optional — local inference |
| RAM | `qwen2.5:3b` ≈ 4–6 GB free; `multilingual-e5-base` ≈ 1 GB on CPU |

**Low‑memory alternative:** `intfloat/multilingual-e5-small` with `EMBEDDING_DIMENSION=384`. Changing models requires re‑embedding the corpus and rebuilding the vector index — the config validator and index guard both enforce this.

### 1 · Backend

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

cp .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"   # → SECRET_KEY
# set NEO4J_PASSWORD to the password you choose below
# set OPENALEX_EMAIL for the polite pool (recommended)

python -c "from src.config import get_settings; s=get_settings(); print(s.app.app_name, s.app.app_env.value)"
```

The last command fails fast with actionable messages if configuration is invalid.

### 2 · Neo4j

```bash
docker run -d --name rg-neo4j \
  -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/YOUR_PASSWORD \
  -v rg-neo4j-data:/data \
  neo4j:5-community
```

Browser: <http://localhost:7474>. Migrations and the vector index are applied automatically at startup.

### 3 · Local LLM (optional)

```bash
ollama pull qwen2.5:3b
ollama serve
```

Without Ollama the API still boots; chat returns a provider error unless Groq is configured. The **frontend** falls back to its labelled demo corpus, so the UI is fully usable offline.

### 4 · Run

```bash
python -m api
# or: uvicorn api.app:create_app --factory --host 0.0.0.0 --port 8000
```

| URL | Purpose |
|---|---|
| <http://localhost:8000/health> | Liveness |
| <http://localhost:8000/health/detail> | Readiness + component probes |
| <http://localhost:8000/api/v1/meta> | Frontend bootstrap |
| <http://localhost:8000/docs> | OpenAPI (development only) |

### 5 · Seed the graph

```bash
python -m src.cli.ingest submit --query "graph neural networks" --max-results 25
python -m src.cli.ingest run-next          # metadata job

pip install -e ".[ml]"                     # embeddings need the ml extra
python -m src.cli.ingest embed --limit 25
python -m src.cli.ingest run-next          # chunking + embedding job
```

### 6 · Ask

```bash
curl -X POST localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"query":"Which methods work best for medical image segmentation with limited labels?"}'

curl -N -X POST localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"query":"ما هي أفضل الطرق لتجزئة الصور الطبية؟","stream":true}'
```

### 7 · Frontend

```bash
cd frontend
npm install          # generates package-lock.json — commit it
npm run dev          # http://localhost:5173 (proxies /api → :8000)
```

---

## ⚙ Configuration

All configuration is environment‑driven, validated with Pydantic v2, and composed in `src/config/settings.py`.

| Env sections | Module |
|---|---|
| `APP_*`, evaluation, monitoring, `FEATURE_*` | `settings.py` |
| `LOG_*` | `logging.py` |
| `NEO4J_*`, `CACHE_*`, `REDIS_*` | `database.py` |
| `LLM_*`, `OLLAMA_*`, provider keys, `GENERATION_*`, `CITATION_*` | `llm.py` |
| `EMBEDDING_*`, `RERANKER_*` | `embeddings.py` |
| `RETRIEVAL_*`, `GRAPH_*`, `RRF_K`, `QUERY_*` | `retrieval.py` |
| `INGESTION_*`, data dirs, sources, `CHUNK_*`, extraction | `ingestion.py` |
| `SECRET_KEY`, JWT, CORS, rate limits, body size | `security.py` |
| concurrency, `QUEUE_*`, `STREAMING_*`, `WORKER_*` | `concurrency.py` |
| `DOCKER_ENV`, `RENDER_ENV`, `PRODUCTION_FRONTEND_URL` | `environments.py` |

### Guarantees

- **Completeness** — a unit test fails if any key in `.env.example` has no typed field. All **176** variables are mapped.
- **Fail fast** — invalid ranges, `CHUNK_OVERLAP ≥ CHUNK_SIZE`, embedding dimension/model mismatch, fallback == primary provider, DB concurrency > pool size, wildcard CORS with credentials, unknown timezone, unimplemented chunking strategy.
- **Production hardening** — `APP_ENV=production` rejects `DEBUG=true`, placeholder `SECRET_KEY` / `NEO4J_PASSWORD`, and enabled‑but‑unconfigured LLM fallback.
- **Secrets** — `SecretStr` throughout; `settings.safe_dump()` masks them for startup logs.
- **AuraDB ready** — `neo4j+s://` URIs negotiate TLS via the scheme; `driver_encrypted` returns `None` so the driver never receives a conflicting flag.
- **Immutable settings** — sections are frozen; use `get_settings()` (cached) everywhere.

```python
from src.config import get_settings
settings = get_settings()
```

### ⚠️ Three inconsistencies in the default template

These are surfaced as startup warnings, not silent behaviour:

| Issue | Default | Recommendation |
|---|---|---|
| Uploads exceed body cap | `INGESTION_MAX_FILE_SIZE_MB=50` vs `MAX_REQUEST_BODY_SIZE_MB=10` | Set `MAX_REQUEST_BODY_SIZE_MB=50` |
| Prompt exceeds local context window | `GENERATION_MAX_CONTEXT_TOKENS=6000` vs `OLLAMA_NUM_CTX=4096` | Set both context budgets to `3000` for local runs |
| Fallback enabled without credentials | `LLM_FALLBACK_ENABLED=true`, empty `GROQ_API_KEY` | Set key + model, or disable fallback |

### Recommended local overrides

```bash
MAX_REQUEST_BODY_SIZE_MB=50
RETRIEVAL_MAX_CONTEXT_TOKENS=3000
GENERATION_MAX_CONTEXT_TOKENS=3000
CHUNK_SIZE=350            # e5 truncates at 512 tokens; sizes are word budgets
OPENALEX_EMAIL=you@example.com
LOG_FORMAT=json           # when shipping logs
```

---

## 🕸 Knowledge graph & migrations

### Node types

`Paper` · `Author` · `Institution` · `ResearchField` · `Concept` · `Methodology` · `Dataset` · `Publication` · `Chunk` · `Job` · `Migration`

### Relationships

| Type | Direction | Meaning |
|---|---|---|
| `AUTHORED` | Author → Paper | Authorship (with `position`) |
| `CITES` | Paper → Paper | Citation (stubs enriched later) |
| `AFFILIATED_WITH` | Author → Institution | Affiliation |
| `BELONGS_TO` | Paper → ResearchField | Field membership |
| `MENTIONS` | Paper → Concept | Concept mention (with `score`) |
| `USES_METHOD` | Paper → Methodology | Methodology usage |
| `USES_DATASET` | Paper → Dataset | Dataset usage |
| `RELATED_TO` | Paper → Paper | General validated relation |
| `PART_OF` | Chunk → Paper | Passage ownership (ADR‑0006) |

Identifiers are stable and source‑prefixed (`openalex:W2741809807`, `openalex:A…`, `openalex:field:17`). Every record carries provenance (`source`, `source_url`, `ingested_at`, `updated_at`); chunks additionally carry `content_hash`, `strategy`, `quality_score`, `embedding_model`, `embedding_dim`, `embedded_at`.

### Migrations

| # | Name | Contents |
|---|---|---|
| 1 | `core_identity_constraints` | Uniqueness for Paper, Author, Institution, Concept, Method, Dataset, Chunk + `chunk_paper` index |
| 2 | `doc_schema_alignment_and_jobs` | ResearchField / Publication / Methodology constraints, drop unused `method_id`, Job uniqueness + `job_state` index |
| 3 | `fulltext_indexes` | `chunk_text`, `paper_title_abstract` |
| 4 | `paper_discovery_indexes` | `paper_year`, `paper_language` |
| — | `chunk_embedding` *(dynamic)* | Vector index, cosine, dimension from validated config |

**Rules**

1. Every statement is `IF NOT EXISTS` / `IF EXISTS` — a crash mid‑migration recovers on restart.
2. **Applied migrations are immutable.** A checksum mismatch aborts startup. Evolve the schema by appending a new `Migration`.
3. The vector index is created at startup from `EMBEDDING_DIMENSION`; an existing index with a different dimension aborts with a re‑embedding message.
4. Only two literals are ever interpolated into Cypher, both validated integers: vector dimension and traversal depth (`*1..{depth}`, capped at 5). Everything else is `$parameterized`.

---

## 🔎 Retrieval, evidence & citation contract

### Channels

| Channel | Implementation | Notes |
|---|---|---|
| **Vector** | `db.index.vector.queryNodes` over `Chunk.embedding` | `query:` prefix, cosine, `RETRIEVAL_SCORE_THRESHOLD` applies here only |
| **Keyword** | `db.index.fulltext.queryNodes` (Lucene, BM25‑style) | Operators escaped, ≤ 12 terms, Arabic preserved, server‑side ranking |
| **Graph** | Seed‑anchored `CITES*1..depth` + shared Concept / Methodology / Dataset | ≤ 10 seeds, ≤ `GRAPH_MAX_NODES`, proximity/shared scoring |

Channels are **selected by the validated plan**, never all‑by‑default. Vector and keyword run concurrently; graph runs second stage using their top hits (or explicit `filters.paper_ids`). Fusion is **Reciprocal Rank Fusion** (`score = Σ 1/(k + rank)`), so heterogeneous scales never mix. Weighted score fusion ships as an evaluated alternative.

**Degradation:** one channel down → others still produce evidence and the failure appears in `channel_errors`; all down → `503`; overall timeout → `504`.

### Evidence package

```jsonc
{
  "query": "…", "language": "ar",
  "items": [{
    "source_id": "S1",
    "paper_id": "openalex:W2101",
    "chunk_id": "openalex:W2101:c0000",
    "title": "…", "text": "…",
    "doi": "10.1016/j.media.2023.102911",
    "source_url": "https://openalex.org/W2101",
    "publication_year": 2023,
    "score": 0.0325, "channels": ["vector", "keyword"]
  }],
  "channels_used": ["vector", "keyword", "graph"],
  "channel_errors": {},
  "total_candidates": 34,
  "latency_ms": 182.4,
  "insufficient_evidence": false,
  "context": "[S1] Title (2023)\n…",
  "context_tokens": 2841
}
```

Context is packed into `RETRIEVAL_MAX_CONTEXT_TOKENS` using a conservative estimator (`max(words, chars/3)`), with sentence‑prefix compression when an item overflows.

### Citation validation

1. Extract `[S1]`, `[S1, S2]`, `[S1;S2]` markers.
2. Resolve each id through `SourceTracker`.
3. **Strip** unresolvable markers, normalize whitespace.
4. `CITATION_REQUIRED=true` with zero valid citations → `citation_warning: true`.
5. `GENERATION_REQUIRE_EVIDENCE=true` + empty evidence + `ALLOW_INSUFFICIENT_EVIDENCE=false` → localized refusal **without calling any provider**.

The streamed `done` event carries the **validated** answer, which may differ from the raw token stream. Clients must reconcile on `done`.

### SSE protocol

```text
event: meta      data: {language, response_language, intent, evidence_count, channels_used, …}
event: token     data: {"delta": "…"}
: heartbeat                                     ← comment keep-alive every 15 s
event: done      data: {answer, citations, evidence, citation_warning, provider, usage, latency_ms}
event: error     data: {code, message}
```

Heartbeats every `STREAMING_HEARTBEAT_INTERVAL`; wall clock `STREAMING_TIMEOUT`; producer cancelled on client disconnect when `REQUEST_CANCELLATION_ENABLED=true`. Mid‑stream provider failure emits `error` — **never a silent provider switch**. Fallback is only permitted before the first token.

---

## 📡 API reference

Base prefix: `/api/v1`. Errors use a uniform envelope:

```json
{ "error": { "code": "not_found", "message": "Paper not found.", "details": null, "request_id": "…" } }
```

Every response carries `X-Request-ID` (echoed if supplied and matching `[A-Za-z0-9._-]{1,64}`, otherwise generated).

| Method | Path | Purpose | Bounds / notes |
|---|---|---|---|
| `GET` | `/health` | Liveness | No dependency checks |
| `GET` | `/health/detail` | Readiness + components | `503` when a critical probe fails; `404` when disabled |
| `GET` | `/api/v1/meta` | Bootstrap: languages, features | Non‑secret only |
| `POST` | `/api/v1/ingestion/openalex` | Queue metadata job | `202`; `max_results ≤ 200` |
| `POST` | `/api/v1/ingestion/embeddings` | Queue chunk+embed job | `202`; `limit ≤ 500`, `paper_ids ≤ 100` |
| `GET` | `/api/v1/jobs/{job_id}` | Job record | id `^[A-Za-z0-9_-]{1,64}$` |
| `POST` | `/api/v1/research/retrieve` | Evidence package | `top_k ≤ 100`, filters validated |
| `POST` | `/api/v1/chat` | Answer (JSON or SSE) | `stream: true` → `text/event-stream` |
| `GET` | `/api/v1/papers` | Search / browse | `q`, `year_from`, `year_to`, `language`, `page`, `page_size ≤ 100`; scan capped at 200; `has_next` probe |
| `GET` | `/api/v1/papers/{paper_id}` | Detail + authors/concepts/counts | authors ≤ 50, concepts ≤ 20 |
| `GET` | `/api/v1/graph/papers/{paper_id}` | Bounded 1‑hop neighbourhood | `limit ≤ 100`, per‑relation cap |
| `GET` | `/docs`, `/redoc`, `/openapi.json` | OpenAPI | **Disabled in production** |

**Authentication and rate limiting are not yet enforced.** Configuration knobs exist and are validated; enforcement lands at M9. Do not expose this build publicly before then.

---

## 🖥 CLI reference

```bash
python -m src.cli.ingest submit --query "graph neural networks" --max-results 50 \
                                [--from-year 2020] [--to-year 2025]
python -m src.cli.ingest embed  --limit 50 [--force]
python -m src.cli.ingest run-next            # dispatches by job kind
python -m src.cli.ingest status --job-id <id>
```

`run-next` exits `0` on `COMPLETED`, `1` on `FAILED` / missing job, and prints `no queued jobs` when idle — suitable for cron or a supervisor loop until the M9 worker replaces it.

---

## 🎨 Frontend

**Art direction — "Spectral Observatory".** Deep indigo/violet fields with a spectral accent set drawn from the subject (citation networks, spectroscopy, multilingual scholarship): cyan, acid lime, hot magenta, amber; rose/emerald/azure for semantics; parchment neutrals in light mode. Layered aurora + grain background, gradient hairlines, glow borrowed by borders and icons, custom scrollbars, staged entrance motion, and a full `prefers-reduced-motion` + user motion toggle path.

### Surfaces

| Route | What it does |
|---|---|
| `/chat` | Suggested prompts, auto‑growing composer, evidence‑depth selector, live SSE tokens with caret, citation chips that open the paper drawer, evidence rail with score meters and channel badges, copy / Markdown export / save‑sources |
| `/papers` | Debounced search, year range, language and concept filters, five sort modes, bulk selection → add to collection, saved views (create/apply/delete), pagination |
| `/graph` | Steerable SVG knowledge‑graph observatory (below) |
| `/collections` | Seeded collections; create / rename / delete with **undo**, add/remove papers, per‑item notes, drag‑to‑reorder, bulk remove with undo, in‑collection filter + sort, Markdown / BibTeX / CSV export |
| `/analytics` | Concept momentum (7 hues + dash patterns + direct labels), concept/method rank bars with pattern fills, venue donut, coverage meter, live year‑range and concept filters |

Global: fixed nav with active‑section state, ⌘K command palette (papers, collections, pages), paper detail drawer, undo toasts, AR/EN toggle with full RTL, light/dark, motion toggle.

### Graph observatory — permanent control region

The graph is an object you steer, so its controls are always visible (never in a modal) and apply live:

| Control | Range |
|---|---|
| Layout | force · radial · grid · timeline |
| Node scale | 0.5 – 2.0 |
| Link distance | 50 – 260 |
| Repulsion | 200 – 2400 |
| Label density | 0 – 100 % |
| Glow | 0 – 14 |
| Drift | 0 – 1.5 |
| Neighbourhood size | 8 – 96 |
| Particles | 0 – 60 |
| Quality | high · balanced · fast |
| Palette | spectral · ember · chlorophyll |
| Grid & guides | toggle |
| Relationship types | 6 independent toggles |
| Actions | reset · randomize · **export SVG** · **export JSON** |

Interaction: drag nodes (pins them), drag background to pan, wheel to zoom around the pointer, hover to highlight incident edges, click a paper to open its drawer, double‑click a paper to expand and merge its neighbourhood. One `requestAnimationFrame` loop drives the damped force simulation, drift and particles; node/edge geometry is written directly to the DOM so React never re‑renders per frame. Exports serialize the **current** state, including positions and palette.

### Data source & demo mode

On load the app probes `GET /api/v1/meta` (1.8 s budget):

- **Live API** — real backend, real corpus.
- **Demo corpus** — a seeded 16‑paper dataset with a local extractive retrieval + synthesis engine that honours the *same* evidence and citation contract (`provider: "demo"`, `model: "extractive-synthesis"`).

The header badge always states which source is active, and a selector can force either mode. If a live request fails mid‑session the app degrades to demo and says so. **The primary experience is completable with no backend running.**

Collections, notes, saved views, language, theme, density and motion persist in `localStorage`. The frontend holds no provider keys, opens no database connection, and executes no Cypher.

---

## 🧪 Testing & verification

```bash
pytest                              # full suite
pytest -m unit                      # fast, hermetic
pytest -m integration               # skipped unless RUN_NEO4J_TESTS=1
pytest --cov=src --cov=api --cov-report=term-missing
```

| Marker | Meaning |
|---|---|
| `unit` | No external services |
| `integration` | Real Neo4j / Ollama |
| `e2e` | Full stack |
| `slow` | Long running |
| `concurrency` | Admission and backpressure |

**Hermetic by design.** `tests/conftest.py` points Neo4j at `bolt://127.0.0.1:1`, which refuses instantly — unit tests never contact a real database and never run migrations against a developer's data. Provider tests use `httpx.MockTransport`; retrieval and chat tests inject fake graph clients and fake embedding generators; the embedding suite runs without torch installed.

**Integration suite** (`RUN_NEO4J_TESTS=1`) verifies real connectivity, migration idempotency, and uniqueness enforcement (duplicate `Paper.id` → `ConflictError`), and cleans up its temporary nodes.

Frontend:

```bash
cd frontend
npm run test        # Vitest: SSE parser, demo retrieval/citations, collections store
npm run typecheck
npm run lint
npm run build
```

---

## 📈 Observability

- **Structured logs** — `LOG_FORMAT=console|json`, ISO‑UTC timestamps, logger names, levels, exception rendering. All stdlib loggers (uvicorn, neo4j) route through the same formatter.
- **Rotation *and* retention** — `LOG_ROTATION="10 MB"` size rollover plus `LOG_RETENTION="7 days"` age pruning, capped at 10 backups. Bounded disk use on free tiers.
- **Request IDs** — bound into contextvars, emitted on every log line, returned in `X-Request-ID`, and included in every error envelope.
- **Access logs** — method, path, status, duration_ms per request.
- **Health** — `/health` liveness; `/health/detail` readiness with per‑component latency and error, `503` when a critical component fails.
- **Never logged** — credentials, provider keys, query parameters, prompt bodies.

Prometheus metrics, token/latency histograms and OpenTelemetry tracing are configured‑for but not yet emitted (M10).

---

## 🔐 Security

| Control | State |
|---|---|
| Parameterized Cypher only | ✅ enforced; labels/relationship types are static constants |
| LLM never executes queries | ✅ it receives text only |
| Secrets server‑side, `SecretStr`, masked dumps | ✅ |
| CORS allowlist; wildcard + credentials rejected | ✅ |
| Body size cap (declared **and** chunked streaming) | ✅ `413` |
| Request‑ID sanitization (log‑injection safe) | ✅ |
| Sanitized `500`s — no internals leaked | ✅ |
| Production config guards | ✅ |
| OpenAPI disabled in production | ✅ |
| Password hashing (bcrypt), JWT | ⏳ M9 |
| Authorization checks | ⏳ M9 |
| Rate limiting | ⏳ M9 (config validated, not enforced) |
| Upload validation / file parsing | ⏳ parsing phase |

Applied migrations are immutable; the schema cannot drift silently. Provider keys never reach the browser. **Do not deploy publicly before M9.**

---

## 📏 Resource bounds

Async I/O does not remove resource limits. Every limit below is configured, validated, and enforced.

| Resource | Limit | Env |
|---|---|---|
| Concurrent requests | 10 (2 per user) | `MAX_CONCURRENT_REQUESTS`, `…_PER_USER` |
| Neo4j operations | 10 ≤ pool 20 | `MAX_CONCURRENT_NEO4J_REQUESTS`, `NEO4J_MAX_CONNECTION_POOL_SIZE` |
| Embedding inference | 2 | `MAX_CONCURRENT_EMBEDDING_REQUESTS` |
| LLM calls | 3 | `MAX_CONCURRENT_LLM_REQUESTS` |
| External API calls | 5 @ 5 req/s | `MAX_CONCURRENT_EXTERNAL_REQUESTS`, `EXTERNAL_API_RATE_LIMIT` |
| DB operation wall clock | 30 s | `NEO4J_TRANSACTION_TIMEOUT` |
| Retrieval wall clock | 20 s | `RETRIEVAL_TIMEOUT` |
| Request / LLM timeout | 60 s | `REQUEST_TIMEOUT`, `LLM_TIMEOUT` |
| Streaming | 120 s, 15 s heartbeat | `STREAMING_TIMEOUT`, `STREAMING_HEARTBEAT_INTERVAL` |
| Graph traversal | depth ≤ 5, ≤ 100 nodes, ≤ 10 seeds | `GRAPH_MAX_DEPTH`, `GRAPH_MAX_NODES` |
| Keyword query | ≤ 12 escaped terms | constant |
| Discovery scan | ≤ 200 candidates, page ≤ 100 | constant / query param |
| Context | ≤ 6000 est. tokens | `RETRIEVAL_MAX_CONTEXT_TOKENS` |
| Body | 10 MB | `MAX_REQUEST_BODY_SIZE_MB` |
| Ingestion | batch 20, 2 concurrent jobs, ≤ 200 results/job | `INGESTION_*` |
| Embedding cache | 1000 entries | `EMBEDDING_CACHE_SIZE` |
| Worker | 1 worker, 600 s job timeout, 3 retries | `QUEUE_*`, `WORKER_*` |

---

## 🚢 Deployment

### Target topology (zero‑cost where practical)

```mermaid
flowchart LR
  U([Users]) --> F[Static React build]
  F --> A[FastAPI · Render Free]
  A --> N[(Neo4j AuraDB Free)]
  A --> L[External LLM · Groq]
  W[Worker process] --> N
  O[Local Ollama] -. development only .-> A
```

### Free‑tier reality check

| Constraint | Consequence |
|---|---|
| Render Free sleeps on idle | Cold starts; first request may exceed client timeouts |
| Render Free ≈ 512 MB RAM | **`multilingual-e5-base` will not fit.** Run ingestion/embedding locally or on a larger host; keep the hosted API retrieval‑only over pre‑embedded data |
| Ephemeral filesystem | `data/` and `logs/` do not survive restarts — raw storage is best‑effort provenance, not an archive |
| AuraDB Free ≈ 200k nodes / 400k relationships | Cap corpus growth; citation stubs consume nodes quickly |
| AuraDB Free pauses when idle | First connection can take tens of seconds; startup connectivity is capped at 5 s |
| Hosted backend cannot reach laptop Ollama | Use an external provider for hosted inference |
| Provider free tiers change | Verify availability and pricing before deploying |

### Startup policy

- **Development** — start *degraded* if Neo4j is unreachable (warning + `503` on `/health/detail`). The API and frontend remain usable.
- **Production** — **fail fast**; the platform's restart policy handles recovery.

### Build

```bash
cd frontend && npm ci && npm run build     # → frontend/dist
```

Serve `dist/` from any static host, or mount it in the API image. Set `PRODUCTION_FRONTEND_URL` so it is merged into the CORS allowlist.

Dockerfiles, Compose, and GitHub Actions workflows are **planned for M10** and are not present in this build.

---

## 📊 Evaluation plan

Required by [`PROJECT_SCOPE.md`](PROJECT_SCOPE.md) §7; harness lands at M10.

| Dimension | Metrics |
|---|---|
| Retrieval | Recall@K · Precision@K · MRR · nDCG |
| Generation | Faithfulness · answer relevance · evidence coverage |
| Citations | Citation precision · citation coverage · source validity |
| Graph | Entity/relationship extraction accuracy · resolution quality |
| Performance | P50 / P95 / P99 latency · throughput · error rate · resource utilization |

Deterministic checks supplement LLM‑based judging wherever possible. `rank-bm25` and `scikit-learn` (the `retrieval` extra) support offline comparison against the server‑side fulltext channel. Performance targets will be **measured**, never assumed from hosting specs.

---

## 🩺 Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Startup aborts with `SECRET_KEY must be…` | `APP_ENV=production` with placeholder secret | Generate a ≥ 32‑char secret |
| `/health/detail` → `503`, `neo4j: error` | DB down or wrong credentials | Start the container; match `NEO4J_PASSWORD` to `NEO4J_AUTH` |
| `Vector index … has dimension 384 but config expects 768` | Model changed without re‑embedding | Re‑embed the corpus and rebuild the index |
| `Migration N checksum mismatch` | An applied migration was edited | Revert it; append a new migration instead |
| Embedding job fails: `Install the 'ml' extra` | Lightweight environment | `pip install -e ".[ml]"` (CPU torch first) |
| Answers truncated / ignore later sources | Prompt exceeds `OLLAMA_NUM_CTX` | Lower context budgets to ≈ 3000 |
| `413` on upload | Body cap below file cap | Raise `MAX_REQUEST_BODY_SIZE_MB` |
| Chat returns `llm_error` | Ollama not running and no Groq key | Start Ollama or configure Groq |
| Frontend shows **Demo corpus** | API unreachable | Start the backend, or force *Live API* in the header selector |
| `429` from OpenAlex | Rate budget exceeded | Set `OPENALEX_EMAIL`; lower `EXTERNAL_API_RATE_LIMIT` |
| Unit tests slow / touch real DB | Custom conftest override | Keep the hermetic `bolt://127.0.0.1:1` fixture |

---

## 📜 Architecture decision log

Formal ADR files land in `docs/adr/` at M10; this table is the authoritative record until then.

| ID | Decision | Rationale |
|---|---|---|
| 0001 | Flat `core/*.py` modules instead of the documented package split | Surface is small; split when size warrants. Avoids churn on tested code |
| 0002 | Health probes at root (`/health`) rather than under `/api/v1` | Platform probe convention (Render, k8s) |
| 0003 | Neo4j fulltext (Lucene/BM25‑style) as the runtime keyword channel | Server‑side ranking scales past process memory, works on AuraDB, adds zero runtime deps. `rank-bm25` retained for offline evaluation |
| 0004 | `neo4j` promoted from the `graph` extra into core at M3 | Its implementation phase began; the extra was removed |
| 0005 | Bespoke SVG graph renderer and charts replace React Flow / Recharts | Full control of palette, glow, layout and export fidelity; one rAF loop; fewer dependencies |
| 0006 | `PART_OF` (Chunk → Paper) added to the relationship set | Documented schema evolution; `paper_id` + index retained |
| 0007 | `Methodology` replaces the M3 `Method` label | Aligns with the reference data model; unused constraint dropped in migration 2 |
| 0008 | Vector index created dynamically from validated dimension | A static migration would hard‑code 768 and break 384‑dim models |
| 0009 | Two validated‑integer literals permitted in Cypher (vector dimension, traversal depth) | Neo4j cannot parameterize hop counts or index dimensions; both are range‑validated |
| 0010 | Frontend demo corpus fallback | The primary experience must be completable without a backend; always labelled, never deceptive |
| 0011 | Unhandled exceptions converted at the request‑context edge | Keeps the error envelope and `X-Request-ID` on `500`s; pure ASGI preserves SSE semantics |
| 0012 | Durable jobs executed out of process, never `BackgroundTasks` | Required by the reference architecture; enables recovery |

---

## 🤝 Contributing conventions

**Layering**

- Routes: validate → delegate → serialize. No business logic.
- Services: workflows, policy, orchestration.
- Repositories: the only place Cypher is written. Static templates + `$parameters`.
- Domain modules (`retrieval/`, `generation/`, `chunking/`, …): pure, independently testable.

**Non‑negotiables**

1. Parameterized Cypher only. Never interpolate user input, model output, labels or relationship types.
2. Every external call has a timeout, a retry policy and a concurrency bound.
3. Every new env var gets a typed field **and** an entry in `.env.example` (the completeness test enforces this).
4. Applied migrations are immutable — append, never edit.
5. New evidence paths must produce resolvable `source_id`s.
6. Heavy ML stays behind an optional extra with a lazy import and a clear error message.
7. No new dependency without a phase justification; record major replacements in the decision log.
8. Frontend: no provider keys, no direct DB access, no backend business logic.

**Quality gates**

```bash
ruff check . && ruff format --check .
mypy
bandit -c pyproject.toml -r src api
pip-audit
pytest
cd frontend && npm run lint && npm run typecheck && npm run test
```

Commit `package-lock.json`; pin and validate production Python versions through a lockfile; rebuild and re‑validate the deployment image after dependency changes.

---

## 🗺 Roadmap

- [x] **M1** Configuration layer, production guards, secret masking
- [x] **M2** App factory, lifespan, structured logging, middleware, health, meta
- [x] **M3** Neo4j client, repositories, migrations, critical probe
- [x] **M4** OpenAlex ingestion, durable jobs, CLI
- [x] **M5** Chunking, quality gate, embeddings, vector index
- [x] **M6** Hybrid retrieval, RRF, reranking, evidence package
- [x] **M7** Generation, provider fallback, citation validation, SSE chat
- [x] **M8** Discovery/graph read APIs + full React frontend
- [ ] **M9** Durable worker (polling, leases, recovery) · authentication · authorization · rate limiting
- [ ] **M10** Evaluation harness · Docker/Compose · GitHub Actions CI/CD · zero‑cost deployment

**Release 1** — arXiv + Crossref · PDF/full‑text pipeline · Lingua + GLiNER extraction & resolution · LLM‑assisted query planning · author intelligence · comparison · literature review.

**Future** — trend intelligence · gap analysis · distributed workers · dedicated inference · advanced multilingual retrieval.

---

## 🧾 Known follow-ups

**Verification debt** — M3–M8 have not been executed. Run the [verification suite](#-verification-status) first.

**Drafting artifacts corrected inline during delivery** (confirm the corrected version is the one in your tree):

| Location | Correction |
|---|---|
| `src/chunking/quality_gate.py` | Use the version whose `__init__` sets `_min_score`; discard the earlier draft |
| `api/routes/v1/ingestion.py` | Use the version with a proper `EmbeddingPipelineDep`, not private‑attribute access |
| `tests/unit/ingestion/test_embedding_pipeline.py` | Use the corrected test without leftover scaffolding |
| `src/generation/citation_validator.py` | The citation‑ordering comprehension is dense; refactor to an ordered loop for readability |
| `frontend/.../GraphPage.tsx` | Load the neighbourhood in `useEffect`, not `useMemo` |

**Not yet implemented:** authentication, authorization, rate limiting, Prometheus metrics, Docker/Compose, CI workflows, evaluation harness, arXiv/Crossref, PDF parsing, entity extraction/resolution, LLM‑assisted planning, author intelligence, comparison, literature review, gap analysis.

---

## 📚 Documents & license

| Document | Contents |
|---|---|
| [`PROJECT_OVERVIEW.md`](PROJECT_OVERVIEW.md) | Vision, objectives, users, capabilities, principles |
| [`PROJECT_SCOPE.md`](PROJECT_SCOPE.md) | In/out of scope, release strategy, acceptance criteria |
| [`SYSTEM_STRUCTURE.md`](SYSTEM_STRUCTURE.md) | Layered architecture, pipelines, data model, orchestration |
| [`TECH_STACK.md`](TECH_STACK.md) | Technology baseline and dependency rules |
| [`PROJECT_STRUCTURE.md`](PROJECT_STRUCTURE.md) | Target repository structure |

**License:** MIT.

**Data & attribution:** metadata from [OpenAlex](https://openalex.org) (CC0); respect source API policies, rate limits and copyright. Full text is only processed where legally and technically accessible. The frontend demo corpus is illustrative sample data, not a live literature snapshot.

---

<div align="center">

**Evidence before generation. Traceability before conclusions.**

Verify citations before relying on any answer.

</div>