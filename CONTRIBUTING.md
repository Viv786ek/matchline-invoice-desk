# Contributing

Run the backend tests from `backend` and the frontend tests and build from `frontend`. The README contains local setup commands.

Keep invoice matching deterministic and add a golden scenario when changing a rule. Add labelled retrieval examples to the appropriate training or evaluation set without mixing the two. Update the evaluation report after changing retrieval behavior.

The CI workflow reference is in `docs/ci-workflow.yml`. The active GitHub Actions location is `.github/workflows/ci.yml`.

Use synthetic examples for contributions. Explain behavior changes and include the relevant test results in the pull request.
