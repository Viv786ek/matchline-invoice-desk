# API documentation

Interactive OpenAPI documentation is available at `/docs` and the schema at `/openapi.json`.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Service readiness |
| GET | `/api/config` | Profile, model and storage settings |
| GET / POST | `/api/cases` | List or process invoice intakes |
| GET | `/api/cases/{id}` | Inspect a case |
| POST | `/api/cases/{id}/decision` | Record an approval or rejection |
| POST | `/api/cases/{id}/rerun` | Recompute an undecided case |
| GET / POST | `/api/documents` | List or ingest policy text |
| GET | `/api/events` | Recent workflow and decision events |
| GET | `/api/metrics` | Counts and measured processing times |
| POST | `/api/evaluations/run` | Run the local golden suite |
| GET | `/api/evaluations/latest` | Latest in-process report |
| GET | `/api/integrations/reference-rate` | Fetch an indicative USD/EUR rate |
| GET | `/api/integrations/public-awards` | Browse recent public federal contract awards |

## Intake

Use the example in `automation/example-intake.json`. An optional `event_id` makes repeated submissions of the same payload return the existing case. Reusing that ID for a different payload returns 409.

```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/cases -ContentType application/json -Body (Get-Content automation/example-intake.json -Raw)
```

## Decision

```json
{"decision":"approve","note":"Supplier confirmed the variance.","corrected_explanation":null}
```

Only undecided cases accept a decision. A second decision returns 409. The note and any correction are recorded in the activity log.
