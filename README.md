# ResearchGraph-AI

Multilingual (Arabic / English) **GraphRAG research intelligence platform**: a Neo4j knowledge
graph of scientific publications combined with vector, keyword, and graph retrieval to produce
**evidence-grounded answers with traceable citations**.

**Status:** Milestone 1 complete — validated configuration layer. See the roadmap below.

## Why GraphRAG?

Classic RAG retrieves isolated chunks. ResearchGraph-AI connects papers, authors, institutions,
concepts, methodologies, and datasets in a graph, so retrieval can follow citations and shared
methods/datasets — enabling comparison, trend, and gap analysis beyond semantic similarity.

## Architecture

Modular monolith (root-level `src/` + `api/`, no `backend/` wrapper):

- **API layer** (`api/`) — thin FastAPI routes, middleware, DI. No business logic.
- **Services** (`src/services/`) — workflows: query intelligence, orchestration, research features.
- **GraphRAG engine** (`src/retrieval/`) — vector + BM25 + graph channels, RRF fusion, evidence building.
- **Generation** (`src/generation/`) — Ollama (local) with optional external providers behind one interface.
- **Data engineering** (`src/ingestion/`, `src/preprocessing/`, `src/chunking/`, `src/extraction/`).
- **Persistence** (`src/graph/`) — repositories only; parameterized Cypher, bounded pools, timeouts.

Design documents: `PROJECT_OVERVIEW.md`, `PROJECT_SCOPE.md`, `SYSTEM_STRUCTURE.md`,
`TECH_STACK.md`, `PROJECT_STRUCTURE.md`.

## Tech stack

| Layer | Choice |
|---|---|
| API | Python 3.12, FastAPI, Pydantic v2, Uvicorn |
| Frontend | React, TypeScript, Vite, Tailwind, React Flow, i18next (AR/EN + RTL) |
| Database | Neo4j (graph + vector indexes), AuraDB Free for deployment |
| Embeddings | `intfloat/multilingual-e5-base` (768-d, `query:` / `passage:` prefixes) |
| LLM | Ollama (`qwen2.5:3b`) locally; Groq optional fallback |
| Jobs | Neo4j-backed job records + separate worker process |

## Quickstart

Prerequisites: Python 3.12, Docker (for Neo4j), Ollama (optional), Node.js LTS (later milestones).

```bash
# 1) Install (core + Neo4j driver + dev tooling; heavy ML extras come later)
python3.12 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# 2) Configure
cp .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"   # paste into SECRET_KEY
# set NEO4J_PASSWORD in .env to the password you choose below

# 3) Local Neo4j (Docker Compose file arrives with the graph milestone)
docker run -d --name rg-neo4j -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/YOUR_PASSWORD -v rg-neo4j-data:/data neo4j:5-community

# 4) Optional local LLM
ollama pull qwen2.5:3b

# 5) Verify configuration (fails fast with actionable errors)
python -c "from src.config import get_settings; s = get_settings(); print(s.app.app_name, s.app.app_env.value)"

# 6) Tests
pytest
```

Later phases install extras only when needed: `pip install -e ".[ml,nlp,parsing,retrieval,auth]"`.
On constrained machines install CPU-only torch first:
`pip install torch --index-url https://download.pytorch.org/whl/cpu`.

### Hardware notes

- `qwen2.5:3b` (quantized) needs roughly 4–6 GB of free RAM; `multilingual-e5-base` ~1 GB on CPU.
- Lighter alternative: `intfloat/multilingual-e5-small` with `EMBEDDING_DIMENSION=384`
  (changing models requires re-embedding the corpus; the config validator enforces dimensions).

## Configuration

All configuration is environment-driven (`.env`), validated with Pydantic v2, and composed in
`src/config/settings.py` from domain modules:

| Env sections | Module |
|---|---|
| `APP_*`, evaluation, monitoring, `FEATURE_*` | `settings.py` |
| `LOG_*` | `logging.py` |
| `NEO4J_*`, `CACHE_*`, `REDIS_*` | `database.py` |
| `LLM_*`, `OLLAMA_*`, provider keys, `GENERATION_*`, `CITATION_*` | `llm.py` |
| `EMBEDDING_*`, `RERANKER_*` | `embeddings.py` |
| `RETRIEVAL_*`, `GRAPH_*`, `RRF_K`, `QUERY_*` | `retrieval.py` |
| `INGESTION_*`, data dirs, sources, `CHUNK_*`, extraction | `ingestion.py` |
| `SECRET_KEY`, JWT, CORS, rate limits | `security.py` |
| concurrency, `QUEUE_*`, `STREAMING_*`, `WORKER_*` | `concurrency.py` |

Guarantees:

- **Every env var is mapped** — a unit test fails if a key in `.env.example` has no field.
- **Fail fast**: invalid ranges, chunk overlap ≥ size, embedding dimension mismatches,
  fallback == primary provider, DB concurrency > pool size, wildcard CORS with credentials.
- **Production hardening**: `APP_ENV=production` rejects `DEBUG=true`, placeholder
  `SECRET_KEY`/`NEO4J_PASSWORD`, and unconfigured LLM fallback.
- **Secrets** are `SecretStr`; `settings.safe_dump()` masks them for startup logs.
- **AuraDB-ready**: `neo4j+s://` URIs handle TLS via the scheme (`driver_encrypted=None`).

Access settings anywhere via the cached dependency-friendly accessor:

```python
from src.config import get_settings
settings = get_settings()
```

## Roadmap

- [x] **M1** Configuration layer + project scaffolding + tests
- [ ] **M2** App factory, lifespan, structured logging, health endpoints
- [ ] **M3** Neo4j client, repositories, constraints/migrations
- [ ] **M4** OpenAlex ingestion (metadata + graph construction)
- [ ] **M5** Chunking, embeddings, Neo4j vector index
- [ ] **M6** Hybrid retrieval (vector + BM25 + graph) with RRF
- [ ] **M7** Evidence-grounded generation + citation validation (Ollama/Groq)
- [ ] **M8** React UI: chat (SSE), paper discovery, graph explorer, AR/EN + RTL
- [ ] **M9** Durable background worker + job lifecycle
- [ ] **M10** Evaluation harness, CI/CD, zero-cost deployment

## Deployment reality check

Targets: one Render Free web service + Neo4j AuraDB Free + static frontend. Free tiers sleep
(cold starts), have no persistent disk, and AuraDB Free caps at ~200k nodes / 400k relationships.
A hosted backend cannot reach Ollama on your laptop; hosted inference uses an external provider.
Concurrency is bounded by configuration, not by wishful thinking.

## Security

Parameterized Cypher only; the LLM never executes database queries. Provider keys stay
server-side. JWT auth with bcrypt hashing, CORS allowlists, rate limiting, request body caps,
and production config guards. Report issues privately before public disclosure.

## License

MIT