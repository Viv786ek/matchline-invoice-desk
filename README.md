# Matchline

**An evidence-led invoice exception desk.** Matchline compares supplier invoices with purchase orders and goods receipts, retrieves the relevant operating policy, and records a human decision.

![Matchline exception desk](docs/desk.jpg)

## Try it

The fastest local path needs Python 3.12 and Node.js 22.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
npm ci --prefix frontend
npm run build --prefix frontend
Set-Location backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

Open [the workspace](http://localhost:8000) or [API documentation](http://localhost:8000/docs). The app starts with synthetic invoices and policies in SQLite. Select an invoice, inspect its evidence, record a decision, or submit a new intake. The demo uses local explanations until a model key is configured.

For PostgreSQL with pgvector and the optional n8n workflow, see [Deployment](DEPLOYMENT.md).

## The business problem

Accounts payable teams need to reconcile what suppliers billed with what was ordered and received. A price or quantity discrepancy can require someone to interpret policy and record a decision. Matchline brings the comparison, supporting evidence and review history into one workspace.

The initial customer scenario is Harbor Retail, a fictional distributor. Its price tolerance is 2%. A second profile, Summit, uses 1%. These are example policies, and the seeded invoices are synthetic.

## What is implemented

- Invoice text parsing, order and receipt comparison, duplicate detection and configurable tolerance profiles.
- Policy ingestion, overlapping chunks, latent semantic vectors, lexical retrieval, reciprocal-rank fusion and a trained relevance reranker.
- PostgreSQL/pgvector storage with a local SQLite option.
- Optional live OpenAI structured explanations with citation validation, usage and latency tracking. Local explanations are explicitly labelled.
- Review decisions, corrections, event history, replay-safe intake IDs and workflow reruns.
- A golden evaluation suite with retrieval, outcome and citation measurements.
- An n8n intake workflow and public adapters for reference rates and federal contract awards.
- React and TypeScript workspace, FastAPI API and Docker Compose.

## Architecture

![Matchline workflow architecture](docs/workflow.svg)

```mermaid
flowchart LR
  UI[React workspace] --> API[FastAPI]
  N8N[n8n intake] --> API
  API --> WF[Invoice workflow]
  WF --> MATCH[Deterministic matching]
  WF --> RET[Hybrid retrieval + reranking]
  RET --> DB[(PostgreSQL / pgvector or SQLite)]
  MATCH --> DB
  WF --> NOTE[Local or optional model explanation]
  API --> REVIEW[Human decision and event history]
  REVIEW --> DB
  API --> RATE[Reference-rate API]
```

## Engineering choices

Matching arithmetic and routing stay deterministic. Retrieval selects supporting policy text. A small supervised reranker is trained on separate synthetic queries, making the demo reproducible without downloading a model. The optional language model writes a review note and cannot approve a case.

PostgreSQL keeps operational records and vectors together. SQLite makes the portfolio demo easy to start. The local semantic representation is fitted on the indexed corpus, so it is suited to this small demonstration and needs a different embedding strategy for a larger deployment.

## Verify

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m pytest -q
..\.venv\Scripts\python.exe -m app.evaluate --output ../reports/evaluation.json
Set-Location ../frontend
npm test
npm run build
```

Read [Architecture](ARCHITECTURE.md), [Evaluation](EVALUATION.md), [Output reliability](GUARDRAILS.md), [API](API_DOCUMENTATION.md), [Deployment](DEPLOYMENT.md), and [Contributing](CONTRIBUTING.md). The [product research](docs/PRODUCT_RESEARCH.md) records the selection rationale. The [portfolio handover](docs/PORTFOLIO.md) includes interview material and a demo script.

The [verification record](docs/VERIFICATION.md) distinguishes local checks from unverified services.

The [evaluation screenshot](docs/evaluations.jpg) shows the report generated in the local workspace.

The GitHub Actions workflow is in `.github/workflows/ci.yml`. A [reference copy](docs/ci-workflow.yml) is also included.

## Scope and limitations

The included workspace uses synthetic data and is intended for a local portfolio demonstration. The parser accepts labelled text rather than scanned PDFs. Policy retrieval and evaluation use a small synthetic corpus. The application records decisions and does not post payments or connect to an ERP.

Cybersecurity controls and assessment are outside this implementation. Do not use this demo with sensitive customer data. PostgreSQL, n8n and live model execution need their respective services. Deployment status is documented in [Deployment](DEPLOYMENT.md).
