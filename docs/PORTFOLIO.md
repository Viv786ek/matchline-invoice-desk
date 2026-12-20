# Portfolio handover

## Project title

**Matchline — AI-assisted invoice exception desk**

## Resume description

Built an invoice exception workspace that reconciles supplier invoices with purchase orders and receipts, retrieves policy evidence, and records human review decisions.

## Technical bullets

- Implemented a FastAPI workflow with Decimal-based matching, configurable tolerances, duplicate detection and replay-safe intake events.
- Built hybrid policy retrieval using TF-IDF, latent semantic vectors, reciprocal-rank fusion and supervised relevance models.
- Added a golden evaluation suite for retrieval ranking, expected findings, citation correctness and local output-support proxies.
- Measured 50% baseline and 75% reranked top-1 accuracy on eight synthetic evaluation queries. The queries informed tuning, so this is a development result.
- Delivered a React and TypeScript workspace for intake, policy inspection, workflow traces and review decisions.
- Added PostgreSQL/pgvector and SQLite storage paths, a reference-rate adapter, an n8n intake workflow, Docker Compose and CI.

Use these bullets only for code you have reviewed and can explain. Live model execution and public deployment require separate configuration and verification.

## GitHub description

An invoice exception desk with policy retrieval, human review, evaluation tooling and a full-stack demo.

## LinkedIn description

I built Matchline to explore how an invoice operations team can combine deterministic matching with AI-assisted policy retrieval. The workspace includes a review queue, traceable evidence, evaluation reports and an event-driven intake adapter.

## FDE interview explanation

Start with Harbor Retail’s invoice review problem. Explain how the team’s price tolerance and receipt rules become configurable matching logic. Walk through a discrepant invoice, retrieve the relevant policy and record the reviewer’s decision. Describe how the same intake contract can be connected to a customer event source.

## AI engineering deep dive

1. Explain the distinction between lexical matching and latent semantic vectors.
2. Describe reciprocal-rank fusion and the features used by the trained reranker.
3. Compare baseline and reranked results in the evaluation report.
4. Explain why numeric support and answer relevance are limited proxies.
5. Walk through structured model output, citation checking and fallback.
6. Discuss the trade-off of rebuilding the small index in one process.

## Two-minute demo script

1. Open the exception desk and identify a case awaiting review.
2. Select the case and inspect its amount, discrepancy and trace.
3. Open the policy evidence and explain the matching rule.
4. Record a reviewer decision and show the activity log.
5. Submit a new intake and inspect the resulting case.
6. Run the evaluation suite and explain the measured baseline and reranked results.
7. Show the integrations view and identify local versus live model mode.
