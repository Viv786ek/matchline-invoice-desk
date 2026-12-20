import re
from time import perf_counter

from .fixtures import GOLDEN_QUERIES, SAMPLE_INTAKES
from .schemas import Intake
from .workflow import compare, explain_with_model, parse_invoice

EXPECTED_CODES = ["price", "quantity", None, "price", None, None, "quantity", None]


def numeric_claim_support(answer: str, evidence: str) -> float:
    pattern = r"(?<![\w-])\d+(?:\.\d+)?"
    claims = [float(x) for x in re.findall(pattern, answer)]
    known = {float(x) for x in re.findall(pattern, evidence)}
    return sum(x in known for x in claims) / len(claims) if claims else 1.0


def run_evaluation(session, retrieval):
    started = perf_counter()
    rows = []
    for query, expected in GOLDEN_QUERIES:
        tick = perf_counter()
        baseline = retrieval.search(session, query, top_k=3, rerank=False)
        ranked = retrieval.search(session, query, top_k=3, rerank=True)
        ids = [r["document_id"] for r in ranked]
        base_ids = [r["document_id"] for r in baseline]
        rows.append({
            "query": query, "expected": expected, "baseline": base_ids, "reranked": ids,
            "baseline_hit": expected in base_ids[:1], "reranked_hit": expected in ids[:1],
            "recall_at_3": float(expected in ids),
            "precision_at_3": sum(x == expected for x in ids) / 3,
            "reciprocal_rank": next((1 / (i + 1) for i, x in enumerate(ids) if x == expected), 0),
            "latency_ms": round((perf_counter() - tick) * 1000, 2),
        })
    outcomes = []
    for raw, expected in zip(SAMPLE_INTAKES, EXPECTED_CODES):
        intake = Intake.model_validate(raw)
        fields = parse_invoice(intake.invoice_text)
        findings = compare(fields, intake, duplicate=False)
        actual = {f["code"] for f in findings}
        target = {expected} if expected else set()
        citations = []
        for finding in findings:
            citations.extend(retrieval.search(session, finding["query"], top_k=1))
        note = explain_with_model(fields, findings, citations, use_model=False)["explanation"]
        evidence = " ".join([str(fields), str(intake.purchase_order.model_dump())] +
                            [f["detail"] for f in findings] + [c["excerpt"] for c in citations])
        outcomes.append({
            "invoice": fields["reference"], "expected": sorted(target), "actual": sorted(actual),
            "outcome_correct": actual == target,
            "citation_correct": bool(citations) and all(c["document_id"] in actual for c in citations) if actual else True,
            "numeric_support": numeric_claim_support(note, evidence),
            "answer_relevance": float(bool(note) and (not findings or any(
                f["detail"] in note for f in findings))),
        })
    mean = lambda values: round(sum(values) / len(values), 4) if values else 0
    return {
        "dataset_version": "policies-v1 / invoices-v1",
        "retrieval": {
            "baseline_top1": mean([r["baseline_hit"] for r in rows]),
            "reranked_top1": mean([r["reranked_hit"] for r in rows]),
            "recall_at_3": mean([r["recall_at_3"] for r in rows]),
            "precision_at_3": mean([r["precision_at_3"] for r in rows]),
            "mrr_at_3": mean([r["reciprocal_rank"] for r in rows]),
        },
        "workflow": {
            "outcome_accuracy": mean([r["outcome_correct"] for r in outcomes]),
            "citation_correctness": mean([r["citation_correct"] for r in outcomes]),
            "numeric_support_proxy": mean([r["numeric_support"] for r in outcomes]),
            "answer_relevance_proxy": mean([r["answer_relevance"] for r in outcomes]),
        },
        "cases": rows, "outcomes": outcomes,
        "elapsed_ms": round((perf_counter() - started) * 1000, 2),
        "model": "local deterministic explanations",
        "tokens": 0, "cost_usd": None,
    }
