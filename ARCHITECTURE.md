# Architecture

## Components

The React workspace calls a FastAPI application. The backend owns invoice parsing, matching, retrieval, review decisions and event records. A single application process keeps the deployment simple. The n8n workflow is an optional event adapter.

Read-only connectors fetch reference rates from Frankfurter and public contract awards from USAspending. Public awards are shown separately from the synthetic invoice workflow.

## Data flow

1. An intake supplies labelled invoice text, order fields, received quantity and a customer profile.
2. The parser normalizes numeric values and extracts fields. Missing values become review findings.
3. Deterministic comparisons check vendor and order references, currency, quantity, unit price, arithmetic and duplicate references.
4. Each finding queries the policy corpus. Lexical TF-IDF and latent semantic vectors produce candidate rankings. Reciprocal-rank fusion combines them. A supervised query classifier and query-document relevance model rerank the candidates.
5. A local note or optional model-generated structured note cites retrieved chunks. Model failure falls back to a local note.
6. The case is ready or needs review. A reviewer records a decision and optional correction. Events and timings remain visible in the workspace.

## Storage

Cases store the intake and computed result. Documents and chunks store policy text and metadata. PostgreSQL uses a 64-dimensional pgvector column and cosine distance for candidate selection. SQLite stores vectors as JSON and ranks them in process. Events record processing and decisions.

The index is rebuilt at startup and after document ingestion. This keeps the small corpus and its fitted representation consistent. It is a single-process design. Larger deployments need a separate index lifecycle and coordinated workers.

## Customer configuration

The `harbor` and `summit` profiles in `backend/app/workflow.py` define price tolerances. Intake selects the profile. Policy text is seeded from `backend/app/fixtures.py` and additional documents can be ingested through the API. A customer rollout would replace the sample policy corpus and validate its matching rules with operations staff.

## Decisions

| Choice | Rationale |
| --- | --- |
| Deterministic matching | Decimal arithmetic and explicit thresholds make routing reproducible. |
| Hybrid retrieval | Lexical terms help with exact policy language while latent vectors capture related phrasing. |
| Trained reranker | A lightweight supervised relevance model ranks candidate pairs without an external model download. |
| PostgreSQL with pgvector | Operational records and vector search share one database. |
| SQLite fallback | A local demo starts without a database service. |
| Optional model adapter | Live generation is explicit and the local fallback remains usable. |
| n8n at the boundary | Event intake can be integrated without duplicating matching logic. |

## Observability

Each case includes stage timings, execution mode, token usage and optional cost. The event stream records decisions and processing. The evaluation endpoint reports a separate held-out query suite. Logs are intentionally lightweight and do not provide a distributed tracing system.
