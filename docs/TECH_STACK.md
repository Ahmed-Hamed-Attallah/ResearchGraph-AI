# ResearchGraph-AI
## Technology Stack

**Version:** 0.1.0  
**Status:** Proposed Technology Baseline

---

## 1. Technology Strategy

ResearchGraph-AI uses a Python-centered backend and a React-based frontend.

The system follows a modular monolith architecture, with clearly separated responsibilities for:
- API delivery
- Application services
- Data processing
- Knowledge graph management
- Retrieval
- Query intelligence
- Generation
- Background execution

The technology stack prioritizes:
- Open-source technologies.
- Low operational costs.
- Local development capabilities.
- Multilingual support.
- Maintainability.
- Reproducible environments.
- Future scalability.

## 2. Backend

| Technology | Purpose |
|---|---|
| Python 3.12 | Primary programming language |
| FastAPI | HTTP API framework |
| Uvicorn | ASGI application server |
| Pydantic v2 | Data validation and schemas |
| Pydantic Settings | Environment configuration |
| AnyIO | Asynchronous concurrency utilities |
| HTTPX | Asynchronous HTTP requests |
| Tenacity | Retry policies |
| Typer | Optional CLI |

FastAPI is responsible for HTTP delivery, request validation, dependency injection, and response handling.

Business logic must remain inside application services and domain modules.

## 3. Frontend

| Technology | Purpose |
|---|---|
| React | UI framework |
| TypeScript | Static typing |
| Vite | Frontend development and build tooling |
| React Router | Client-side routing |
| Tailwind CSS | Styling |
| TanStack Query | Server-state management |
| Zustand | Lightweight client-state management |
| Axios or Fetch | HTTP communication |
| React Flow | Knowledge graph visualization |
| Recharts | Analytics visualization |
| i18next / react-i18next | Internationalization |

The frontend must support:
- English.
- Arabic.
- RTL and LTR layouts.
- Responsive interfaces.
- Streaming responses.
- Interactive graph exploration.

The frontend must not contain provider API keys or privileged database access.

## 4. Database and Knowledge Graph

### Primary Database

**Neo4j**

Purpose:
- Research entity storage.
- Relationship management.
- Graph traversal.
- Citation relationships.
- Author and methodology connections.
- Graph-based retrieval.

Recommended integration:

- Official Neo4j Python Driver.
- Asynchronous sessions.
- Parameterized Cypher.
- Connection pooling.
- Indexes and constraints.
- Explicit transaction timeouts.

Neo4j is the primary persistent database for the initial release.

### Vector Search

Initial approach:
- Neo4j vector indexes.

This avoids introducing another independently hosted database during the initial deployment.

The vector storage strategy may be replaced or extended if benchmarks demonstrate that a dedicated vector database is necessary.

### Caching

Initial:
- In-process bounded cache.

Future:
- Redis for distributed caching and coordination.

Redis is not mandatory for the initial MVP.

## 5. LLM Infrastructure

### Local Provider

**Ollama**

Purpose:
- Local inference.
- Development.
- Offline experimentation.
- Optional fallback when external services are unavailable.

### External Providers

Initial integration:
- Groq.

Optional future integrations:
- OpenAI.
- Anthropic.
- Google Gemini.

All providers must implement a shared provider interface.

Provider selection must support:
- Timeouts.
- Retry policies.
- Rate-limit handling.
- Provider health checks.
- Fallback policies.
- Token and latency tracking.

External provider availability and pricing must be verified before deployment.

## 6. Embedding Models

Initial candidate:

`intfloat/multilingual-e5-base`

Purpose:
- Multilingual document embeddings.
- Arabic and English semantic retrieval.
- Cross-language retrieval experiments.

Important implementation requirements:
- Use the `query:` prefix for query embeddings.
- Use the `passage:` prefix for document embeddings.
- Validate embedding dimensions.
- Normalize vectors consistently.
- Support batch generation.
- Benchmark model quality and resource usage.

Smaller multilingual models should be evaluated as alternatives for constrained hosting environments.

The embedding model must be versioned because changing models may require re-embedding the corpus.

## 7. NLP and Information Extraction

| Technology | Purpose |
|---|---|
| Lingua | Language detection |
| GLiNER | Entity extraction |
| Transformers | Model integration |
| Sentence Transformers | Embedding models |
| RapidFuzz | Fuzzy matching |
| Regex | Text normalization |
| PyMuPDF | PDF text extraction |
| BeautifulSoup | HTML parsing |
| LXML | XML processing |

Entity extraction and relationship extraction should use configurable model/provider abstractions.

Extracted entities and relationships must be validated before graph insertion.

## 8. Retrieval and Ranking

| Technology | Purpose |
|---|---|
| Neo4j | Graph and vector retrieval |
| BM25 / rank-bm25 | Keyword retrieval |
| Sentence Transformers | Semantic retrieval |
| scikit-learn | Supporting ranking and evaluation utilities |
| Reciprocal Rank Fusion | Result fusion |
| Cross-encoder | Optional reranking |

Retrieval channels must be selected according to query intent rather than executing every channel for every request.

## 9. Background Processing

Initial approach:
- Separate worker process.
- Persistent job records in Neo4j.
- Bounded worker concurrency.
- Explicit job state transitions.
- Retry and recovery logic.

Future options:
- Redis.
- Dramatiq.
- Celery.
- RQ.

FastAPI BackgroundTasks must only be used for short, noncritical tasks, not durable ingestion workflows.

## 10. Authentication and Security

| Technology | Purpose |
|---|---|
| Pydantic | Request validation |
| python-jose | JWT handling |
| Passlib / bcrypt | Password hashing integration |
| Cryptography | Encryption utilities |
| FastAPI dependencies | Authorization checks |

Use secure password hashing, appropriate token expiration, access control, and server-side secret management.

The authentication design must be reviewed and tested before production use.

## 11. Testing

| Technology | Purpose |
|---|---|
| Pytest | Testing framework |
| pytest-asyncio | Asynchronous tests |
| pytest-cov | Coverage |
| HTTPX | API tests |
| pytest-mock | Mocking |
| Ruff | Linting and formatting |
| Mypy | Static type checking |
| Bandit | Security checks |
| pip-audit | Dependency vulnerability checks |

Testing categories:
- Unit.
- Integration.
- API.
- End-to-end.
- Concurrency.
- Retrieval evaluation.
- Generation evaluation.

## 12. Evaluation

Candidate tools:
- RAGAS.
- DeepEval.
- Custom evaluation scripts.

Metrics:
- Recall@K.
- Precision@K.
- MRR.
- nDCG.
- Faithfulness.
- Answer relevance.
- Citation precision.
- Citation coverage.

LLM-based evaluation must be supplemented by deterministic checks where possible.

## 13. Observability

Initial:
- structlog.
- Python logging.
- Prometheus client.
- Health endpoints.

Optional future:
- OpenTelemetry.
- Distributed tracing.
- Prometheus server.
- Grafana.

Observability must include:
- Request IDs.
- Latency.
- Error rates.
- Retrieval timing.
- LLM provider timing.
- Token usage.
- Job status.
- Resource utilization.

## 14. Deployment and DevOps

| Technology | Purpose |
|---|---|
| Docker | Containerization |
| Docker Compose | Local infrastructure |
| GitHub Actions | CI/CD |
| Render | Initial backend deployment |
| Neo4j AuraDB Free | Managed graph database |
| Git | Version control |

The initial deployment should minimize independent services and infrastructure costs.

## 15. Development Tools

- Ubuntu Linux.
- Visual Studio Code or another Python-compatible IDE.
- Git and GitHub.
- Python virtual environments.
- Node.js LTS.
- npm.
- Make.
- Bash.

## 16. Dependency Management Rules

1. Pin and validate production dependency versions through a lockfile.
2. Separate runtime dependencies from development dependencies.
3. Keep optional integrations in separate dependency groups.
4. Avoid installing heavy ML packages into lightweight environments unless required.
5. Test dependency compatibility before upgrading.
6. Document major dependency changes.
7. Rebuild and validate the deployment image after dependency changes.

## 17. Technology Decisions

The stack is a proposed baseline, not a requirement to install every package immediately.

Each technology should be introduced when its implementation phase begins.

A technology may be replaced if benchmarking or operational constraints demonstrate a better alternative. Any major replacement must be recorded in an Architecture Decision Record.