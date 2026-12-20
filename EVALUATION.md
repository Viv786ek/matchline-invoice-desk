# Evaluation

## Dataset and method

`backend/app/fixtures.py` contains eight synthetic policy documents, 38 training queries, eight evaluation queries and eight invoice scenarios. Training queries fit the relevance models. The evaluation queries are excluded from model fitting.

The evaluation compares fused retrieval with reranked retrieval. It measures top-1 accuracy, precision at 3, recall at 3 and mean reciprocal rank at 3. Each held-out query has one relevant document, so precision at 3 can reach at most one third under this definition. The workflow checks compare expected finding codes with actual codes.

Citation correctness checks whether the retrieved policy document matches the expected finding code. Numeric support checks whether numeric values in the note appear in the supplied evidence. Answer relevance is a deterministic proxy based on the presence of a computed finding. These proxies do not establish full semantic faithfulness.

## Run

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m app.evaluate --output ../reports/evaluation.json
```

The workspace's Evaluations view runs the same suite. Its latest result is held in process memory. The CLI writes a reproducible report to disk. The suite uses local explanations and incurs no model token usage.

## Results

See [the measured report](reports/evaluation.json) for per-query rankings, scenario outcomes and elapsed time. Results are specific to this small synthetic corpus. Latency varies by machine.

In the recorded run, fused retrieval reached 50% top-1 accuracy and reranking reached 75%. Recall at 3 was 100%, and mean reciprocal rank at 3 was 0.8542. The eight invoice scenarios matched their expected finding codes. These figures are demonstration measurements.

The [initial report](reports/retrieval-v1.json) showed 50% reranked top-1 accuracy. After inspecting its errors, the training set was expanded and a query classifier was added to the reranking stage. The current report ranks the duplicate and total policies first for their respective examples. Currency and missing-field queries still rank another policy first.

The evaluation queries informed this refinement. A new, independently labelled set is needed to estimate generalization.

## Limitations and regression practice

The corpus is too small to establish performance on customer documents. Each query has one labelled relevant policy, and the train and evaluation language can be similar. Expand labels with real, appropriately available examples before making general quality claims.

The test suite checks the evaluation is repeatable, outcome accuracy on the bundled cases, parsing, matching, review decisions, retrieval filtering, retries and model-adapter fallback. The prompt version is `explain_v1`. A change to the prompt or model should be assessed against representative model outputs before rollout.
