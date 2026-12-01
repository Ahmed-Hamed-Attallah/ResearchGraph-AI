# ResearchGraph-AI
## Project Scope

**Version:** 0.1.0  
**Status:** Initial Development

---

## 1. Project Scope Statement

ResearchGraph-AI will provide a multilingual scientific research intelligence platform built around a Neo4j knowledge graph and a hybrid GraphRAG retrieval architecture.

The initial release will prioritize a functional, reliable, and evaluable research workflow rather than attempting to implement every advanced AI capability immediately.

## 2. In-Scope Features

### 2.1 Research Data Sources

Initial integrations:

- OpenAlex
- arXiv
- Crossref

Supported data:
- Publication metadata
- Titles and abstracts
- Authors
- Institutions
- DOIs
- Publication dates
- Citation relationships where available
- Research concepts and fields
- Full-text documents when legally and technically accessible

The system must respect source API policies, copyright restrictions, and rate limits.

### 2.2 Document Processing

- PDF text extraction
- Metadata extraction
- Text cleaning
- Language detection
- Arabic and English normalization
- Semantic chunking
- Chunk quality validation
- Duplicate detection
- Entity extraction
- Relationship extraction
- Entity resolution

### 2.3 Knowledge Graph

Initial node types:

- Paper
- Author
- Institution
- ResearchField
- Concept
- Methodology
- Dataset
- Publication

Initial relationship types:

- AUTHORED
- CITES
- AFFILIATED_WITH
- BELONGS_TO
- MENTIONS
- USES_METHOD
- USES_DATASET
- RELATED_TO

The schema may evolve based on actual research data and evaluation results.

### 2.4 Retrieval

The system will implement:

1. Vector retrieval
2. Keyword retrieval
3. Graph retrieval
4. Hybrid retrieval
5. Reciprocal Rank Fusion
6. Optional reranking
7. Evidence selection
8. Context construction

### 2.5 Query Intelligence

- Language detection
- Query normalization
- Intent classification
- Entity recognition
- Entity linking
- Ambiguity detection
- Query expansion
- Query translation when beneficial
- Multi-intent decomposition
- Structured retrieval planning
- Retrieval plan validation

### 2.6 Answer Generation

- Local Ollama integration
- Optional external LLM providers
- Evidence-grounded generation
- Citation generation
- Citation validation
- Arabic and English formatting
- Insufficient-evidence handling
- Provider timeout and fallback handling

### 2.7 Research Services

Initial research capabilities:

- Paper discovery
- Paper summarization
- Author intelligence
- Citation analysis
- Methodology comparison
- Dataset discovery
- Concept exploration
- Research trend analysis
- Literature review assistance
- Research gap exploration

Research gap identification must be presented as evidence-based analysis or potential gaps, not as proof that no previous research exists.

### 2.8 User Interface

React application with:

- Research chat
- Paper discovery
- Paper details
- Author profiles
- Interactive knowledge graph
- Research comparison
- Research analytics
- Saved research collections
- Arabic and English interface
- Right-to-left layout support

### 2.9 Backend and Infrastructure

- FastAPI backend
- Neo4j database
- Asynchronous request handling
- Bounded concurrency
- Background ingestion jobs
- Request cancellation
- Server-Sent Events streaming
- Authentication and authorization
- Rate limiting
- Logging and monitoring
- Docker-based development
- Automated testing
- GitHub Actions CI/CD

## 3. Out-of-Scope for Initial Release

The following features are not part of the initial implementation:

1. Training foundation language models from scratch.
2. Developing a proprietary embedding model from scratch.
3. Autonomous research agents capable of unrestricted external actions.
4. Unrestricted execution of generated Cypher queries.
5. Guaranteed discovery of every relevant scientific publication.
6. Guaranteed identification of all research gaps.
7. Real-time synchronization with every academic database.
8. Large-scale distributed microservices.
9. Enterprise-grade multi-region deployment.
10. Unlimited concurrent users.
11. Paid infrastructure requirements for the initial deployment.
12. Automatic downloading of copyrighted full-text publications without permission.

These features may be considered in future releases.

## 4. Deployment Scope

Initial deployment target:

- One FastAPI application instance.
- React frontend served by the application or a supported static hosting service.
- Neo4j AuraDB Free.
- Render Free where available and suitable.
- GitHub Actions for CI/CD.
- Local Ollama for development and optional self-hosted inference.

External LLM APIs are optional and may have free-tier limits or paid usage.

The project must not assume that free hosting provides persistent local storage, continuous availability, or unlimited resources.

## 5. Performance and Reliability Objectives

Initial engineering objectives:

- Non-blocking I/O for asynchronous operations.
- Bounded database connection pools.
- Bounded LLM and embedding concurrency.
- Explicit request timeouts.
- Controlled background job execution.
- Graceful handling of provider failures.
- Request cancellation.
- Observable request lifecycle.
- No unbounded queues.

Performance targets must be established through actual benchmarks rather than assumed from architecture or hosting specifications.

## 6. Security Scope

- Secure password hashing.
- Token-based authentication.
- Authorization checks.
- Secret management through environment variables.
- CORS configuration.
- Request validation.
- Parameterized database queries.
- Safe handling of uploaded documents.
- API rate limiting.
- Protection against arbitrary query execution.
- No exposure of provider API keys to the frontend.

## 7. Evaluation Scope

The project must include evaluation for:

### Retrieval
- Recall@K
- Precision@K
- MRR
- nDCG

### Generation
- Faithfulness
- Answer relevance
- Evidence coverage

### Citations
- Citation precision
- Citation coverage
- Source validity

### Graph
- Entity extraction accuracy
- Relationship extraction accuracy
- Entity resolution quality

### Performance
- P50 latency
- P95 latency
- P99 latency
- Throughput
- Error rate
- Resource utilization

## 8. Release Strategy

### MVP

- Data ingestion from at least one research source.
- Basic scientific metadata and graph construction.
- Vector and keyword retrieval.
- Basic graph retrieval.
- Multilingual query handling.
- Evidence-grounded research chat.
- Citation display.
- Basic React interface.
- Automated tests.
- Deployable Docker application.

### Release 1

- All initial data connectors.
- Hybrid retrieval and reranking.
- Interactive graph explorer.
- Author and citation intelligence.
- Paper comparison.
- Background ingestion jobs.
- Authentication and saved collections.
- Performance evaluation.

### Future Releases

- Advanced literature review.
- Research trend intelligence.
- Improved knowledge gap analysis.
- Advanced multilingual retrieval.
- Distributed worker infrastructure.
- Additional data providers.
- More advanced research analytics.

## 9. Acceptance Criteria

The initial release is acceptable when:

1. A user can discover scientific papers.
2. A user can ask Arabic or English research questions.
3. The query intelligence layer produces a validated retrieval plan.
4. The retrieval layer returns relevant research evidence.
5. The generation layer produces answers grounded in that evidence.
6. Citations can be traced to retrieved sources.
7. The graph can be explored through the frontend.
8. Long-running ingestion jobs do not block interactive requests.
9. Errors and resource limits are handled explicitly.
10. Automated tests and evaluation results are available.

## 10. Scope Management

Any new feature must be evaluated against:
- Project objectives.
- Implementation complexity.
- Hardware and hosting constraints.
- Maintenance cost.
- Security implications.
- Evaluation requirements.

New functionality must not silently expand the initial release scope.