# Output reliability and review

The workflow uses typed intake and output schemas, deterministic matching and human review. Missing invoice fields and policy discrepancies produce review findings. The model receives computed findings and retrieved policy excerpts and returns a structured note.

The adapter checks that cited chunk IDs exist in the retrieved context. A malformed response, unavailable provider or invalid citation falls back to a local explanation. Model output never changes matching results or records an approval. Reviewers can record a correction and a decision note.

Tests cover missing fields, tolerance boundaries, repeated invoice references, review state transitions and model fallback. The evaluation report measures citation correctness and a limited numeric-support proxy.

The workspace is a synthetic-data demonstration. Cybersecurity controls and assessment are outside the scope of this implementation.
