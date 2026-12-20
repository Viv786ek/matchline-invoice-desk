# Deployment

## Local development

The README has the SQLite setup. For hot reload, start the API from `backend` with `uvicorn app.main:app --reload --port 8000`, then run `npm run dev` from `frontend`. Vite forwards API requests to port 8000.

## Docker Compose

```powershell
Copy-Item .env.example .env
# Set MATCHLINE_DB_PASSWORD in .env before starting Compose.
docker compose up --build
```

Open http://localhost:8000 and http://localhost:8000/docs. Compose starts the app and PostgreSQL with pgvector. The database volume persists cases and policies.

To include n8n, use `docker compose --profile automation up --build`. Open http://localhost:5678 and import `automation/intake.json` from the mounted `/workflows` directory or the repository. The workflow calls the API at `http://api:8000` within Compose. Activate the workflow and send the example intake to its production webhook. Keep the same `event_id` on retries.

The n8n workflow is an event adapter. Matching and decisions remain in the API. The HTTP step retries up to three times. The sample n8n image uses the latest tag, so pin a tested version for a repeatable deployment.

## Live model

Copy `.env.example` to `.env` for Compose, or set the corresponding process environment variables for a direct run. Set `OPENAI_API_KEY` and optionally `OPENAI_MODEL`. New intakes and reruns use the provider when configured. Seed data and evaluations always use local explanations. Provider errors fall back to local explanations and are labelled accordingly.

If current per-million-token rates are supplied through `MODEL_INPUT_USD_PER_M` and `MODEL_OUTPUT_USD_PER_M`, the app estimates cost from returned token usage. Without both rates, cost is unknown. Provider usage can incur charges.

## Public hosting options

The following limits were checked on 20 December 2026. Recheck provider terms before provisioning.

| Option | Fit and constraints |
| --- | --- |
| Render free web service | The Docker blueprint in `render.yaml` hosts the combined app. Render documents 15-minute idle spin-down and roughly one-minute wake-up. Free services have no persistent disk. |
| Render free PostgreSQL | Limited to 1 GB and expires 30 days after creation. It is a short-lived demo option. |
| Neon Free | PostgreSQL option for a longer-lived demo. Neon documents 100 CU-hours and 5 GB public transfer per project per month, with 1 GB storage per project. Compute is suspended when allowances are exhausted. |

Sources are [Render free limits](https://render.com/docs/free), [Render pricing](https://render.com/pricing), [Render FastAPI deployment](https://render.com/docs/deploy-fastapi) and [Neon plans](https://neon.com/docs/introduction/plans).

The recommended demo path is the Render Docker service with a separately provisioned Neon database. Create the database and provide its connection URL as `DATABASE_URL` in the service settings. The database must support the vector extension. Leave the model variable unset for a local-explanation demo, or configure it if paid model usage is desired. The blueprint does not provision an n8n instance. Run the included workflow through a separately available n8n instance.

The local Compose setup reads its database connection value from `.env`. The hosted application needs a persistent database for durable records. Without one, SQLite on a free service can be lost on restart.

## Deployment status

No public URL is included in this handover. A hosting account and database connection are required to deploy and verify the public service. Docker Compose and n8n execution require Docker or a separately running n8n instance. See the test results in the handover for what was verified locally.

## Demo scope

This is a synthetic-data portfolio demonstration. Cybersecurity controls and assessment are outside this implementation. Do not use it with sensitive customer data or treat it as a production deployment.
