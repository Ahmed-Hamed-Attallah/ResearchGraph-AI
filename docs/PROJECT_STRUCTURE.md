# ResearchGraph-AI
## Complete Project Structure

```text
ResearchGraph-AI/
│
├── .github/
│   ├── workflows/
│   │   ├── ci.yml
│   │   ├── backend-tests.yml
│   │   ├── frontend-tests.yml
│   │   ├── integration-tests.yml
│   │   ├── e2e-tests.yml
│   │   ├── concurrency-tests.yml
│   │   ├── docker-build.yml
│   │   ├── deploy.yml
│   │   ├── security.yml
│   │   └── dependency-review.yml
│   │
│   ├── ISSUE_TEMPLATE/
│   │   ├── bug_report.md
│   │   ├── feature_request.md
│   │   └── architecture_proposal.md
│   │
│   ├── pull_request_template.md
│   └── dependabot.yml
│
├── src/
│   ├── __init__.py
│   │
│   ├── config/
│   │   ├── __init__.py
│   │   ├── settings.py
│   │   ├── environments.py
│   │   ├── logging.py
│   │   ├── database.py
│   │   ├── llm.py
│   │   ├── embeddings.py
│   │   ├── retrieval.py
│   │   ├── ingestion.py
│   │   ├── security.py
│   │   ├── concurrency.py
│   │   └── constants.py
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   │
│   │   ├── exceptions/
│   │   │   ├── __init__.py
│   │   │   ├── base.py
│   │   │   ├── configuration.py
│   │   │   ├── database.py
│   │   │   ├── ingestion.py
│   │   │   ├── extraction.py
│   │   │   ├── embeddings.py
│   │   │   ├── retrieval.py
│   │   │   ├── generation.py
│   │   │   ├── orchestration.py
│   │   │   ├── authentication.py
│   │   │   └── validation.py
│   │   │
│   │   ├── logging/
│   │   │   ├── __init__.py
│   │   │   ├── logger.py
│   │   │   ├── formatters.py
│   │   │   ├── filters.py
│   │   │   └── request_context.py
│   │   │
│   │   ├── security/
│   │   │   ├── __init__.py
│   │   │   ├── encryption.py
│   │   │   ├── hashing.py
│   │   │   ├── tokens.py
│   │   │   ├── permissions.py
│   │   │   └── sanitization.py
│   │   │
│   │   ├── lifecycle/
│   │   │   ├── __init__.py
│   │   │   ├── factory.py
│   │   │   ├── lifespan.py
│   │   │   ├── startup.py
│   │   │   └── shutdown.py
│   │   │
│   │   ├── events/
│   │   │   ├── __init__.py
│   │   │   ├── base.py
│   │   │   ├── event_bus.py
│   │   │   └── event_types.py
│   │   │
│   │   ├── monitoring/
│   │   │   ├── __init__.py
│   │   │   ├── metrics.py
│   │   │   ├── health.py
│   │   │   └── tracing.py
│   │   │
│   │   └── constants/
│   │       ├── __init__.py
│   │       ├── application.py
│   │       ├── graph.py
│   │       ├── retrieval.py
│   │       └── languages.py
│   │
│   ├── ingestion/
│   │   ├── __init__.py
│   │   │
│   │   ├── connectors/
│   │   │   ├── __init__.py
│   │   │   ├── base.py
│   │   │   ├── openalex.py
│   │   │   ├── arxiv.py
│   │   │   ├── crossref.py
│   │   │   └── connector_manager.py
│   │   │
│   │   ├── parsers/
│   │   │   ├── __init__.py
│   │   │   ├── base.py
│   │   │   ├── pdf_parser.py
│   │   │   ├── html_parser.py
│   │   │   ├── json_parser.py
│   │   │   ├── xml_parser.py
│   │   │   ├── markdown_parser.py
│   │   │   └── metadata_parser.py
│   │   │
│   │   ├── pipelines/
│   │   │   ├── __init__.py
│   │   │   ├── ingestion_pipeline.py
│   │   │   ├── metadata_pipeline.py
│   │   │   ├── fulltext_pipeline.py
│   │   │   ├── batch_pipeline.py
│   │   │   └── incremental_pipeline.py
│   │   │
│   │   ├── storage/
│   │   │   ├── __init__.py
│   │   │   ├── raw_storage.py
│   │   │   ├── processed_storage.py
│   │   │   └── manifest_storage.py
│   │   │
│   │   ├── deduplication/
│   │   │   ├── __init__.py
│   │   │   ├── duplicate_detector.py
│   │   │   ├── doi_matcher.py
│   │   │   └── similarity_matcher.py
│   │   │
│   │   └── validators/
│   │       ├── __init__.py
│   │       ├── source_validator.py
│   │       ├── metadata_validator.py
│   │       └── document_validator.py
│   │
│   ├── preprocessing/
│   │   ├── __init__.py
│   │   ├── cleaning.py
│   │   ├── normalization.py
│   │   ├── language_detection.py
│   │   ├── arabic_normalization.py
│   │   ├── english_normalization.py
│   │   ├── text_validation.py
│   │   ├── metadata_enrichment.py
│   │   └── preprocessing_pipeline.py
│   │
│   ├── chunking/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── chunker.py
│   │   ├── strategies.py
│   │   ├── semantic_chunker.py
│   │   ├── recursive_chunker.py
│   │   ├── scientific_chunker.py
│   │   ├── section_chunker.py
│   │   ├── chunk_metadata.py
│   │   └── quality_gate.py
│   │
│   ├── extraction/
│   │   ├── __init__.py
│   │   ├── entity_extractor.py
│   │   ├── relationship_extractor.py
│   │   ├── metadata_extractor.py
│   │   ├── keyword_extractor.py
│   │   ├── concept_extractor.py
│   │   ├── methodology_extractor.py
│   │   ├── dataset_extractor.py
│   │   └── extraction_pipeline.py
│   │
│   ├── resolution/
│   │   ├── __init__.py
│   │   ├── entity_resolution.py
│   │   ├── author_resolution.py
│   │   ├── paper_resolution.py
│   │   ├── institution_resolution.py
│   │   ├── concept_resolution.py
│   │   └── relationship_resolution.py
│   │
│   ├── embeddings/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── model_manager.py
│   │   ├── embedding_generator.py
│   │   ├── text_embeddings.py
│   │   ├── query_embeddings.py
│   │   ├── batch_embeddings.py
│   │   ├── embedding_cache.py
│   │   ├── model_registry.py
│   │   └── vector_index.py
│   │
│   ├── graph/
│   │   ├── __init__.py
│   │   │
│   │   ├── client.py
│   │   ├── connection.py
│   │   ├── session_manager.py
│   │   │
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   ├── nodes.py
│   │   │   ├── relationships.py
│   │   │   ├── properties.py
│   │   │   └── constraints.py
│   │   │
│   │   ├── repositories/
│   │   │   ├── __init__.py
│   │   │   ├── base.py
│   │   │   ├── paper_repository.py
│   │   │   ├── author_repository.py
│   │   │   ├── institution_repository.py
│   │   │   ├── concept_repository.py
│   │   │   ├── methodology_repository.py
│   │   │   ├── dataset_repository.py
│   │   │   ├── publication_repository.py
│   │   │   ├── chunk_repository.py
│   │   │   └── job_repository.py
│   │   │
│   │   ├── queries/
│   │   │   ├── __init__.py
│   │   │   ├── papers.py
│   │   │   ├── authors.py
│   │   │   ├── citations.py
│   │   │   ├── concepts.py
│   │   │   ├── methodologies.py
│   │   │   ├── datasets.py
│   │   │   └── graph_traversal.py
│   │   │
│   │   ├── builders/
│   │   │   ├── __init__.py
│   │   │   ├── paper_builder.py
│   │   │   ├── author_builder.py
│   │   │   ├── concept_builder.py
│   │   │   ├── relationship_builder.py
│   │   │   └── graph_builder.py
│   │   │
│   │   ├── validators/
│   │   │   ├── __init__.py
│   │   │   ├── graph_validator.py
│   │   │   ├── integrity_validator.py
│   │   │   └── relationship_validator.py
│   │   │
│   │   └── migrations/
│   │       ├── __init__.py
│   │       ├── migration_manager.py
│   │       └── versions/
│   │
│   ├── retrieval/
│   │   ├── __init__.py
│   │   │
│   │   ├── vector/
│   │   │   ├── __init__.py
│   │   │   ├── vector_retriever.py
│   │   │   └── vector_filters.py
│   │   │
│   │   ├── keyword/
│   │   │   ├── __init__.py
│   │   │   ├── bm25_retriever.py
│   │   │   ├── keyword_index.py
│   │   │   └── text_search.py
│   │   │
│   │   ├── graph/
│   │   │   ├── __init__.py
│   │   │   ├── graph_retriever.py
│   │   │   ├── graph_traversal.py
│   │   │   ├── citation_retriever.py
│   │   │   └── relationship_retriever.py
│   │   │
│   │   ├── hybrid/
│   │   │   ├── __init__.py
│   │   │   ├── hybrid_retriever.py
│   │   │   └── retrieval_router.py
│   │   │
│   │   ├── fusion/
│   │   │   ├── __init__.py
│   │   │   ├── base.py
│   │   │   ├── reciprocal_rank_fusion.py
│   │   │   └── score_fusion.py
│   │   │
│   │   ├── reranking/
│   │   │   ├── __init__.py
│   │   │   ├── base.py
│   │   │   ├── cross_encoder.py
│   │   │   └── reranker_manager.py
│   │   │
│   │   ├── context/
│   │   │   ├── __init__.py
│   │   │   ├── context_builder.py
│   │   │   ├── context_compressor.py
│   │   │   └── token_budget.py
│   │   │
│   │   └── evidence/
│   │       ├── __init__.py
│   │       ├── evidence_builder.py
│   │       ├── evidence_validator.py
│   │       └── source_tracker.py
│   │
│   ├── generation/
│   │   ├── __init__.py
│   │   │
│   │   ├── providers/
│   │   │   ├── __init__.py
│   │   │   ├── base.py
│   │   │   ├── ollama.py
│   │   │   ├── groq.py
│   │   │   ├── openai.py
│   │   │   ├── anthropic.py
│   │   │   ├── google.py
│   │   │   └── provider_manager.py
│   │   │
│   │   ├── prompts/
│   │   │   ├── __init__.py
│   │   │   ├── prompt_manager.py
│   │   │   ├── research_chat.py
│   │   │   ├── summarization.py
│   │   │   ├── comparison.py
│   │   │   ├── literature_review.py
│   │   │   └── citation_analysis.py
│   │   │
│   │   ├── answers/
│   │   │   ├── __init__.py
│   │   │   ├── answer_generator.py
│   │   │   ├── answer_validator.py
│   │   │   └── answer_formatter.py
│   │   │
│   │   ├── citations/
│   │   │   ├── __init__.py
│   │   │   ├── citation_generator.py
│   │   │   ├── citation_validator.py
│   │   │   └── citation_formatter.py
│   │   │
│   │   ├── formatting/
│   │   │   ├── __init__.py
│   │   │   ├── language_formatter.py
│   │   │   ├── arabic_formatter.py
│   │   │   └── response_formatter.py
│   │   │
│   │   └── fallback/
│   │       ├── __init__.py
│   │       ├── fallback_manager.py
│   │       └── provider_recovery.py
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   │
│   │   ├── platform/
│   │   │   ├── __init__.py
│   │   │   ├── health_service.py
│   │   │   ├── metrics_service.py
│   │   │   ├── cache_service.py
│   │   │   ├── audit_service.py
│   │   │   └── event_service.py
│   │   │
│   │   ├── identity/
│   │   │   ├── __init__.py
│   │   │   ├── authentication_service.py
│   │   │   ├── authorization_service.py
│   │   │   ├── user_service.py
│   │   │   ├── session_service.py
│   │   │   ├── token_service.py
│   │   │   ├── conversation_service.py
│   │   │   ├── usage_service.py
│   │   │   └── quota_service.py
│   │   │
│   │   ├── query_intelligence/
│   │   │   ├── __init__.py
│   │   │   │
│   │   │   ├── language/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── language_detector.py
│   │   │   │   └── language_router.py
│   │   │   │
│   │   │   ├── normalization/
│   │   │   │   ├── __init__.py
│   │   │   │   └── query_normalizer.py
│   │   │   │
│   │   │   ├── understanding/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── query_understander.py
│   │   │   │   └── query_analyzer.py
│   │   │   │
│   │   │   ├── intent/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── intent_classifier.py
│   │   │   │   └── intent_types.py
│   │   │   │
│   │   │   ├── entities/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── query_entity_extractor.py
│   │   │   │   └── entity_linker.py
│   │   │   │
│   │   │   ├── translation/
│   │   │   │   ├── __init__.py
│   │   │   │   └── query_translator.py
│   │   │   │
│   │   │   ├── expansion/
│   │   │   │   ├── __init__.py
│   │   │   │   └── query_expander.py
│   │   │   │
│   │   │   ├── decomposition/
│   │   │   │   ├── __init__.py
│   │   │   │   └── query_decomposer.py
│   │   │   │
│   │   │   ├── planning/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── retrieval_planner.py
│   │   │   │   ├── strategy_selector.py
│   │   │   │   └── plan_builder.py
│   │   │   │
│   │   │   └── validation/
│   │   │       ├── __init__.py
│   │   │       ├── plan_validator.py
│   │   │       └── ambiguity_detector.py
│   │   │
│   │   ├── orchestration/
│   │   │   ├── __init__.py
│   │   │   ├── request_manager.py
│   │   │   ├── request_context.py
│   │   │   ├── request_executor.py
│   │   │   ├── concurrency_controller.py
│   │   │   ├── connection_manager.py
│   │   │   ├── queue_manager.py
│   │   │   ├── worker_manager.py
│   │   │   ├── retry_manager.py
│   │   │   ├── timeout_manager.py
│   │   │   ├── cancellation_manager.py
│   │   │   ├── streaming_manager.py
│   │   │   └── backpressure_manager.py
│   │   │
│   │   ├── research/
│   │   │   ├── __init__.py
│   │   │   ├── discovery/
│   │   │   │   ├── __init__.py
│   │   │   │   └── paper_discovery_service.py
│   │   │   ├── summarization/
│   │   │   │   ├── __init__.py
│   │   │   │   └── summarization_service.py
│   │   │   ├── literature_review/
│   │   │   │   ├── __init__.py
│   │   │   │   └── literature_review_service.py
│   │   │   ├── comparison/
│   │   │   │   ├── __init__.py
│   │   │   │   └── comparison_service.py
│   │   │   ├── citation_analysis/
│   │   │   │   ├── __init__.py
│   │   │   │   └── citation_analysis_service.py
│   │   │   ├── author_intelligence/
│   │   │   │   ├── __init__.py
│   │   │   │   └── author_intelligence_service.py
│   │   │   ├── dataset_discovery/
│   │   │   │   ├── __init__.py
│   │   │   │   └── dataset_discovery_service.py
│   │   │   ├── trends/
│   │   │   │   ├── __init__.py
│   │   │   │   └── trend_analysis_service.py
│   │   │   ├── concept_exploration/
│   │   │   │   ├── __init__.py
│   │   │   │   └── concept_exploration_service.py
│   │   │   └── gap_analysis/
│   │   │       ├── __init__.py
│   │   │       └── research_gap_service.py
│   │   │
│   │   ├── evaluation/
│   │   │   ├── __init__.py
│   │   │   ├── evaluation_service.py
│   │   │   ├── retrieval_evaluation_service.py
│   │   │   ├── generation_evaluation_service.py
│   │   │   ├── citation_evaluation_service.py
│   │   │   └── graph_evaluation_service.py
│   │   │
│   │   └── export/
│   │       ├── __init__.py
│   │       ├── markdown_exporter.py
│   │       ├── bibtex_exporter.py
│   │       ├── csv_exporter.py
│   │       └── pdf_exporter.py
│   │
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── common.py
│   │   ├── pagination.py
│   │   ├── user.py
│   │   ├── paper.py
│   │   ├── author.py
│   │   ├── institution.py
│   │   ├── concept.py
│   │   ├── methodology.py
│   │   ├── dataset.py
│   │   ├── document.py
│   │   ├── chunk.py
│   │   ├── query.py
│   │   ├── retrieval.py
│   │   ├── evidence.py
│   │   ├── answer.py
│   │   ├── citation.py
│   │   ├── graph.py
│   │   ├── conversation.py
│   │   ├── ingestion.py
│   │   ├── job.py
│   │   ├── analytics.py
│   │   └── errors.py
│   │
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── dates.py
│   │   ├── identifiers.py
│   │   ├── hashing.py
│   │   ├── text.py
│   │   ├── tokenization.py
│   │   ├── async_utils.py
│   │   ├── file_utils.py
│   │   └── validation.py
│   │
│   └── cli/
│       ├── __init__.py
│       ├── app.py
│       ├── ingest.py
│       ├── evaluate.py
│       ├── graph.py
│       └── maintenance.py
│
├── api/
│   ├── __init__.py
│   ├── router.py
│   │
│   ├── dependencies/
│   │   ├── __init__.py
│   │   ├── database.py
│   │   ├── authentication.py
│   │   ├── authorization.py
│   │   ├── services.py
│   │   ├── pagination.py
│   │   └── rate_limit.py
│   │
│   ├── middleware/
│   │   ├── __init__.py
│   │   ├── cors.py
│   │   ├── request_id.py
│   │   ├── logging.py
│   │   ├── error_handler.py
│   │   ├── security_headers.py
│   │   └── rate_limit.py
│   │
│   └── routes/
│       ├── __init__.py
│       └── v1/
│           ├── __init__.py
│           ├── health.py
│           ├── auth.py
│           ├── users.py
│           ├── chat.py
│           ├── conversations.py
│           ├── papers.py
│           ├── authors.py
│           ├── institutions.py
│           ├── concepts.py
│           ├── datasets.py
│           ├── methodologies.py
│           ├── graph.py
│           ├── research.py
│           ├── analytics.py
│           ├── ingestion.py
│           ├── jobs.py
│           ├── collections.py
│           ├── exports.py
│           └── usage.py
│
├── frontend/
│   ├── public/
│   │   ├── favicon.ico
│   │   ├── logo.svg
│   │   └── images/
│   │
│   ├── src/
│   │   ├── app/
│   │   │   ├── App.tsx
│   │   │   ├── router.tsx
│   │   │   ├── providers.tsx
│   │   │   └── layouts/
│   │   │       ├── MainLayout.tsx
│   │   │       ├── AuthLayout.tsx
│   │   │       └── DashboardLayout.tsx
│   │   │
│   │   ├── components/
│   │   │   ├── ui/
│   │   │   ├── layout/
│   │   │   ├── navigation/
│   │   │   ├── charts/
│   │   │   ├── graphs/
│   │   │   ├── forms/
│   │   │   ├── feedback/
│   │   │   └── shared/
│   │   │
│   │   ├── features/
│   │   │   ├── auth/
│   │   │   │   ├── components/
│   │   │   │   ├── hooks/
│   │   │   │   ├── services/
│   │   │   │   └── types/
│   │   │   │
│   │   │   ├── chat/
│   │   │   │   ├── components/
│   │   │   │   ├── hooks/
│   │   │   │   ├── services/
│   │   │   │   ├── streaming/
│   │   │   │   └── types/
│   │   │   │
│   │   │   ├── papers/
│   │   │   │   ├── components/
│   │   │   │   ├── hooks/
│   │   │   │   ├── services/
│   │   │   │   └── types/
│   │   │   │
│   │   │   ├── authors/
│   │   │   │   ├── components/
│   │   │   │   ├── hooks/
│   │   │   │   ├── services/
│   │   │   │   └── types/
│   │   │   │
│   │   │   ├── graph/
│   │   │   │   ├── components/
│   │   │   │   ├── nodes/
│   │   │   │   ├── edges/
│   │   │   │   ├── hooks/
│   │   │   │   ├── services/
│   │   │   │   └── types/
│   │   │   │
│   │   │   ├── research/
│   │   │   │   ├── discovery/
│   │   │   │   ├── comparison/
│   │   │   │   ├── literature-review/
│   │   │   │   ├── trends/
│   │   │   │   ├── gap-analysis/
│   │   │   │   └── components/
│   │   │   │
│   │   │   ├── analytics/
│   │   │   │   ├── components/
│   │   │   │   ├── charts/
│   │   │   │   ├── hooks/
│   │   │   │   └── services/
│   │   │   │
│   │   │   ├── collections/
│   │   │   │   ├── components/
│   │   │   │   ├── hooks/
│   │   │   │   └── services/
│   │   │   │
│   │   │   └── settings/
│   │   │       ├── components/
│   │   │       ├── hooks/
│   │   │       └── services/
│   │   │
│   │   ├── hooks/
│   │   ├── services/
│   │   │   ├── api.ts
│   │   │   ├── auth.ts
│   │   │   └── streaming.ts
│   │   │
│   │   ├── store/
│   │   ├── types/
│   │   ├── utils/
│   │   ├── constants/
│   │   ├── i18n/
│   │   │   ├── index.ts
│   │   │   ├── en.json
│   │   │   └── ar.json
│   │   │
│   │   ├── styles/
│   │   │   ├── globals.css
│   │   │   ├── themes.css
│   │   │   └── rtl.css
│   │   │
│   │   └── main.tsx
│   │
│   ├── tests/
│   │   ├── unit/
│   │   ├── integration/
│   │   └── e2e/
│   │
│   ├── .env.example
│   ├── index.html
│   ├── package.json
│   ├── package-lock.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── vitest.config.ts
│   ├── eslint.config.js
│   └── playwright.config.ts
│
├── tests/
│   ├── conftest.py
│   │
│   ├── fixtures/
│   │   ├── papers.py
│   │   ├── authors.py
│   │   ├── documents.py
│   │   ├── queries.py
│   │   └── graph_data.py
│   │
│   ├── unit/
│   │   ├── config/
│   │   ├── core/
│   │   ├── ingestion/
│   │   ├── preprocessing/
│   │   ├── chunking/
│   │   ├── extraction/
│   │   ├── resolution/
