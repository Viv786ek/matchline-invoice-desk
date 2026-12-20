# Verification record

## Local checks

| Check | Result |
| --- | --- |
| Backend tests | 15 passed, with one Starlette TestClient deprecation warning |
| Frontend tests | 2 passed |
| TypeScript and Vite build | Passed |
| Local HTTP | Health returned ready, the app returned 200, and eight seeded cases were listed |
| Frankfurter connector | Live USD/EUR reference response received on 20 December 2026 |
| USAspending connector | Live public contract search returned five awards on 20 December 2026 |
| Workspace screenshots | Captured from the local app |
| Evaluation | See [the measured report](../reports/evaluation.json) |

## Not verified

Docker was unavailable in the local environment. The PostgreSQL and n8n runtime paths therefore remain unverified. The n8n payload contract and replay behavior are covered by backend tests.

No live language-model request was made because no model credential was available. The adapter is covered by tests with simulated provider responses. Public hosting has not been provisioned.

The package installation reported dependency advisories. They remain unassessed. Cybersecurity controls and assessment are outside this implementation. The workspace is intended for synthetic demonstrations.

The GitHub Actions workflow is included at `.github/workflows/ci.yml`, with a reference copy at `docs/ci-workflow.yml`. Its hosted execution has not been verified.
