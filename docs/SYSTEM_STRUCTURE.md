# ResearchGraph-AI
## System Architecture

**Version:** 0.1.0  
**Architecture Style:** Modular Monolith  
**Backend:** FastAPI  
**Frontend:** React  
**Primary Database:** Neo4j

---

## 1. Architecture Overview

ResearchGraph-AI follows a modular monolith architecture.

The application is deployed as a cohesive backend application with clearly separated internal modules.

The architecture separates:

1. Presentation Layer.
2. API Delivery Layer.
3. Application Services Layer.
4. Query Intelligence Layer.
5. GraphRAG Retrieval Layer.
6. Generation Layer.
7. Data Engineering Layer.
8. Persistence Layer.
9. Background Processing Layer.
10. Evaluation and Observability Layer.

The architecture must support independent development and testing of individual modules without introducing unnecessary network boundaries.

## 2. High-Level System Architecture

```mermaid
flowchart TB
    U[User]

    subgraph FRONTEND["React Frontend"]
        UI[Application UI]
        CHAT[Research Chat]
        GRAPH[Graph Explorer]
        PAPERS[Paper Discovery]
        ANALYTICS[Research Analytics]
    end

    subgraph BACKEND["FastAPI Application"]
        API[API Routes and Middleware]

        subgraph SERVICES["Application Services"]
            AUTH[Identity Services]
            QUERY[Query Intelligence Engine]
            ORCH[Request Orchestrator]
            RESEARCH[Research Services]
        end

        subgraph GRAPHRAG["GraphRAG Engine"]
            RETRIEVAL[Hybrid Retrieval]
            VECTOR[Vector Retrieval]
            KEYWORD[Keyword Retrieval]
            GRAPHRET[Graph Retrieval]
            FUSION[Result Fusion and Reranking]
            EVIDENCE[Evidence Construction]
        end

        GEN[Generation Engine]
        VALIDATOR[Answer and Citation Validation]
    end

    subgraph DATA["Persistence and Data"]
        NEO[(Neo4j)]
        FILES[Document Storage]
    end

    subgraph EXTERNAL["External Providers"]
        OLLAMA[Ollama]
        LLM[External LLM APIs]
        SOURCES[OpenAlex / arXiv / Crossref]
    end

    U --> UI
    UI --> CHAT
    UI --> GRAPH
    UI --> PAPERS
    UI --> ANALYTICS

    CHAT --> API
    GRAPH --> API
    PAPERS --> API
    ANALYTICS --> API

    API --> AUTH
    API --> ORCH
    ORCH --> QUERY
    QUERY --> RETRIEVAL

    RETRIEVAL --> VECTOR
    RETRIEVAL --> KEYWORD
    RETRIEVAL --> GRAPHRET

    VECTOR --> NEO
    KEYWORD --> NEO
    GRAPHRET --> NEO

    VECTOR --> FUSION
    KEYWORD --> FUSION
    GRAPHRET --> FUSION

    FUSION --> EVIDENCE
    EVIDENCE --> GEN

    GEN --> OLLAMA
    GEN --> LLM
    GEN --> VALIDATOR

    VALIDATOR --> API

    SOURCES --> FILES
    FILES --> NEO
```

## 3. Frontend Architecture

The React frontend is responsible for:

- User interaction.
- Application navigation.
- Research chat.
- Paper discovery.
- Graph visualization.
- Research analytics.
- User preferences.
- Arabic and English presentation.

The frontend communicates with FastAPI through versioned HTTP endpoints.

For streamed responses, Server-Sent Events (SSE) should be used.

The frontend must not:
- Connect directly to Neo4j.
- Store privileged API credentials.
- Execute database queries.
- Implement backend business logic.

## 4. API Delivery Layer

The API layer is responsible for:

- HTTP routing.
- Request validation.
- Response serialization.
- Authentication and authorization.
- Middleware.
- Error handling.
- Rate limiting.
- Streaming responses.
- Dependency injection.

API routes should remain thin.

They must delegate application operations to services rather than implementing complex business logic themselves.

## 5. Query Intelligence Engine

The Query Intelligence Engine interprets user questions and creates validated retrieval plans.

### Internal Components

- Language Detection.
- Query Normalization.
- Intent Classification.
- Entity Extraction.
- Entity Linking.
- Ambiguity Detection.
- Translation.
- Query Expansion.
- Query Decomposition.
- Retrieval Planning.
- Plan Validation.

### Query Pipeline

```mermaid
flowchart TD
    A[User Question]
    B[Input Validation]
    C[Language Detection]
    D[Query Normalization]
    E[Intent Classification]
    F[Entity Extraction and Linking]
    G[Ambiguity Detection]
    H[Query Decomposition]
    I[Retrieval Planning]
    J[Pydantic Plan Validation]
    K[GraphRAG Engine]

    A --> B --> C --> D --> E --> F --> G
    G --> H --> I --> J --> K
```

### Retrieval Plan

The engine should produce structured data containing:

- Original query.
- Detected language.
- Response language.
- User intent.
- Extracted entities.
- Query variations.
- Search filters.
- Retrieval strategies.
- Maximum results.
- Graph traversal depth.
- Reranking requirements.
- Context budget.
- Clarification requirements.

The LLM may recommend a retrieval strategy but must never execute arbitrary Cypher.

The application converts validated plans into approved parameterized database operations.

## 6. GraphRAG Retrieval Engine

The GraphRAG Engine retrieves research evidence using multiple retrieval strategies.

### Retrieval Components

**Vector Retrieval**

Find semantically relevant papers and document chunks.

**Keyword Retrieval**

Find publications using exact terms, keywords, and BM25-style ranking.

**Graph Retrieval**

Explore relationships between papers, authors, concepts, methods, datasets, and citations.

**Hybrid Retrieval**

Combine retrieval channels based on query intent.

**Fusion**

Combine ranked results using Reciprocal Rank Fusion or another evaluated fusion strategy.

**Reranking**

Optionally apply a cross-encoder to improve result ordering.

**Evidence Construction**

Build a structured evidence package containing:
- Source identifiers.
- Paper metadata.
- Relevant text passages.
- Graph relationships.
- Retrieval scores.
- Citation metadata.

### Retrieval Pipeline

```mermaid
flowchart TD
    A[Validated Retrieval Plan]
    B{Select Retrieval Channels}

    C[Vector Retrieval]
    D[Keyword Retrieval]
    E[Graph Retrieval]

    F[Result Fusion]
    G[Deduplication]
    H[Optional Reranking]
    I[Evidence Validation]
    J[Context Construction]

    A --> B
    B --> C
    B --> D
    B --> E
    C --> F
    D --> F
    E --> F
    F --> G --> H --> I --> J
```

Not every request must execute all retrieval channels.

The query plan determines the appropriate retrieval strategy.

## 7. Generation Engine

The Generation Engine transforms retrieved evidence into research answers.

### Components

- LLM Provider Manager.
- Local Ollama Adapter.
- External API Adapters.
- Prompt Management.
- Answer Generator.
- Citation Generator.
- Citation Validator.
- Language Formatter.
- Fallback Handler.

### Generation Pipeline

```mermaid
flowchart TD
    A[Validated Evidence]
    B[Context Construction]
    C[Prompt Construction]
    D[LLM Provider Selection]
    E[Answer Generation]
    F[Answer Validation]
    G[Citation Validation]
    H[Language Formatting]
    I[Final Response]

    A --> B --> C --> D --> E --> F --> G --> H --> I
```

Generation requirements:

1. Answers must be grounded in retrieved evidence.
2. Citations must refer to actual sources.
3. Insufficient evidence must be communicated.
4. The response language should follow the user question.
5. Unsupported claims must not be presented as established facts.
6. Provider errors must be handled explicitly.

## 8. Data Engineering Architecture

The ingestion system transforms external scientific data into validated graph records.

### Data Sources

- OpenAlex.
- arXiv.
- Crossref.
- User-uploaded documents where supported.

### Ingestion Pipeline

```mermaid
flowchart TD
    A[External Research Sources]
    B[Source Connectors]
    C[Raw Data]
    D[Document Parsing]
    E[Preprocessing]
    F[Chunking]
    G[Chunk Quality Gate]
    H[Embedding Generation]
    I[Entity and Relationship Extraction]
    J[Entity Resolution]
    K[Graph Validation]
    L[Neo4j Persistence]
    M[Vector Indexing]

    A --> B --> C --> D --> E --> F --> G
    G --> H
    G --> I --> J --> K --> L
    H --> L
    L --> M
```

Ingestion must support:
- Duplicate detection.
- Batch processing.
- Retry policies.
- Failure tracking.
- Incremental updates.
- Data provenance.
- Source attribution.
- Job recovery.

## 9. Knowledge Graph Data Model

### Initial Node Types

| Node | Description |
|---|---|
| Paper | Scientific publication |
| Author | Publication author |
| Institution | Research institution |
| ResearchField | Research area |
| Concept | Scientific concept |
| Methodology | Research method |
| Dataset | Research dataset |
| Publication | Journal, conference or venue |

### Initial Relationships

| Relationship | Meaning |
|---|---|
| AUTHORED | Author wrote paper |
| CITES | Paper cites another paper |
| AFFILIATED_WITH | Author belongs to institution |
| BELONGS_TO | Paper belongs to research field |
| MENTIONS | Paper mentions concept |
| USES_METHOD | Paper uses methodology |
| USES_DATASET | Paper uses dataset |
| RELATED_TO | General validated research relationship |

All nodes and relationships must have stable identifiers and appropriate provenance metadata.

The schema will evolve through documented migrations.

## 10. Request Orchestration Architecture

The Request Orchestration Engine manages the lifecycle of user requests.

Responsibilities:

- Request tracking.
- Concurrency control.
- Connection management.
- Timeouts.
- Retry policies.
- Cancellation.
- Streaming.
- Backpressure.
- Background job coordination.

### Interactive Request Flow

```mermaid
flowchart TD
    A[Incoming Request]
    B[Authentication and Rate Limit]
    C[Concurrency Admission]
    D[Query Intelligence]
    E[Retrieval]
    F[Evidence Validation]
    G[Generation]
    H[Citation Validation]
    I[Response Streaming]
    J[Completion]

    A --> B --> C --> D --> E --> F --> G --> H --> I --> J
```

### Resource Management

Separate concurrency limits must exist for:

- Database operations.
- Embedding inference.
- LLM requests.
- External API calls.
- Background ingestion jobs.

Async programming does not eliminate resource constraints.

The application must reject or defer excess requests rather than allowing unlimited work to accumulate.

## 11. Background Job Architecture

Long-running operations must be separated from interactive user requests.

Examples:
- Bulk ingestion.
- Large PDF processing.
- Batch embedding generation.
- Entity extraction.
- Graph rebuilding.
- Evaluation runs.

### Job Lifecycle

```text
SUBMITTED
    ↓
QUEUED
    ↓
RUNNING
    ├── COMPLETED
    ├── FAILED
    ├── RETRYING
    └── CANCELLED
```

Jobs must persist their state and support recovery after application restarts.

The initial architecture may use Neo4j-backed job records and a separate worker process.

A distributed queue can be introduced when operational requirements justify it.

## 12. Database Architecture

Neo4j is the primary persistent database.

It stores:
- Research entities.
- Graph relationships.
- Publication metadata.
- Document chunk metadata.
- Vector representations.
- Ingestion job records.
- Relevant application records where appropriate.

Database access must be isolated behind repositories.

All database queries must:
- Use parameters.
- Respect authorization and data access rules.
- Have appropriate limits.
- Have timeouts.
- Avoid unbounded graph traversal.

The application must use a shared application-scoped Neo4j driver with controlled connection pooling.

## 13. Security Architecture

Security boundaries include:

- Frontend-to-API authentication.
- User authorization.
- Request validation.
- Rate limiting.
- Secret management.
- File validation.
- Database query safety.
- Provider API isolation.

The LLM must not receive unrestricted database execution permissions.

Sensitive credentials must never be exposed to the browser.

## 14. Deployment Architecture

Initial deployment:

```mermaid
flowchart TB
    USER[Users]
    FRONTEND[React Application]
    API[FastAPI Application]
    DB[(Neo4j AuraDB Free)]
    LLM[External LLM API]
    LOCAL[Local Ollama for Development]
    WORKER[Background Worker]

    USER --> FRONTEND
    FRONTEND --> API
    API --> DB
    API --> LLM
    WORKER --> DB
    LOCAL -. Development .-> API
```

The initial public deployment should use:
- One backend application instance where feasible.
- A built React frontend.
- Managed Neo4j database.
- Optional external LLM provider.

Local Ollama is primarily a development/self-hosted option. A remotely hosted backend cannot access Ollama running on a developer's laptop unless an appropriate network connection is explicitly configured.

The deployment must account for:
- Free-tier sleeping.
- Memory and CPU restrictions.
- Request timeouts.
- Database quotas.
- External provider rate limits.
- Ephemeral local filesystem limitations.

## 15. Scalability Strategy

### Stage 1 — Local Development

- Docker-based environment.
- Local Neo4j.
- Local Ollama.
- One API process.
- One worker.

### Stage 2 — Initial Public Deployment

- One deployed API application.
- Managed Neo4j.
- Bounded request concurrency.
- External LLM provider where necessary.
- Controlled background processing.

### Stage 3 — Increased Workload

- Multiple API instances.
- Shared distributed queue.
- Redis-backed coordination and rate limiting.
- Separate worker deployments.
- Centralized observability.

### Stage 4 — Advanced Scaling

- Dedicated inference infrastructure.
- Dedicated embedding services.
- Optimized graph storage.
- Distributed ingestion.
- Advanced caching.
- Horizontal scaling.

Scaling must be driven by measured bottlenecks, not assumptions.

## 16. Architecture Principles

1. Modular monolith before microservices.
2. Clear separation of responsibilities.
3. Dependency injection for shared resources.
4. Repository pattern for database access.
5. Application services for workflows.
6. Parameterized Cypher only.
7. Evidence-first generation.
8. Bounded concurrency.
9. Explicit error handling.
10. Reproducible configuration.
11. Testable module boundaries.
12. Documented architectural decisions.

## 17. Architecture Acceptance Criteria

The architecture is correctly implemented when:

- Frontend communicates only through approved API interfaces.
- API routes delegate work to services.
- Query intelligence produces validated retrieval plans.
- Retrieval supports vector, keyword and graph strategies.
- Generation uses validated evidence.
- Citations are traceable.
- Database access uses repositories and safe queries.
- Long-running jobs execute independently of interactive requests.
- Resource limits are enforced.
- Application startup and shutdown manage resources correctly.
- Individual modules can be tested independently.