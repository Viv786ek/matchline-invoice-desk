import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app.evaluation import numeric_claim_support
from app.fixtures import SAMPLE_INTAKES
from app.integrations import public_awards, reference_rate
from app.main import create_app
from app.retrieval import split_text
from app.schemas import Intake
from app.workflow import compare, explain_with_model, parse_invoice


@pytest.fixture
def client(tmp_path):
    app = create_app("sqlite:///" + (tmp_path / "test.db").as_posix())
    with TestClient(app) as client:
        yield client


def test_parse_aliases_and_decimal_values():
    fields = parse_invoice("Invoice number: INV-9\nSupplier: Acme\nPurchase order: PO-2\n"
                           "Currency: usd\nQty: 2\nPrice per unit: 1,250.50\nInvoice total: 2,501.00")
    assert fields == {"reference": "INV-9", "vendor": "Acme", "po": "PO-2", "currency": "USD",
                      "quantity": "2", "unit_price": "1250.50", "total": "2501.00"}


def test_missing_and_invalid_values_go_to_review():
    raw = {**SAMPLE_INTAKES[2], "invoice_text": "Invoice: INV-X\nQuantity: invalid\nTotal: NaN"}
    intake = Intake.model_validate(raw)
    assert "missing" in {f["code"] for f in compare(parse_invoice(intake.invoice_text), intake, False)}


def test_profile_tolerance_changes_outcome():
    raw = SAMPLE_INTAKES[5]
    harbor = Intake.model_validate(raw)
    summit = Intake.model_validate({**raw, "profile": "summit"})
    fields = parse_invoice(raw["invoice_text"])
    assert not compare(fields, harbor, False)
    assert not compare(fields, summit, False)
    changed = {**fields, "unit_price": "24.36", "total": "2192.4"}
    assert not compare(changed, harbor, False)
    assert "price" in {f["code"] for f in compare(changed, summit, False)}


def test_intake_review_and_duplicate(client):
    raw = {**SAMPLE_INTAKES[0], "invoice_text": SAMPLE_INTAKES[0]["invoice_text"].replace("INV-1048", "INV-NEW")}
    response = client.post("/api/cases", json=raw)
    assert response.status_code == 201
    case = response.json()
    assert case["status"] == "needs_review"
    assert case["findings"][0]["code"] == "price"
    assert case["citations"]
    assert case["mode"] in ("local", "local_fallback", "openai")
    decision = client.post(f"/api/cases/{case['id']}/decision",
                           json={"decision": "approve", "note": "Supplier confirmed variance"})
    assert decision.status_code == 200
    assert decision.json()["status"] == "approved"
    assert client.post(f"/api/cases/{case['id']}/decision",
                       json={"decision": "reject", "note": "Second decision"}).status_code == 409
    duplicate = client.post("/api/cases", json=raw).json()
    assert "duplicate" in {f["code"] for f in duplicate["findings"]}
    assert any(e["kind"] == "approved" and e["case_id"] == case["id"] for e in client.get("/api/events").json())


def test_rerun_and_invalid_intake(client):
    assert client.post("/api/cases", json={"invoice_text": "short"}).status_code == 422
    assert client.get("/api/cases/unknown").status_code == 404
    response = client.post("/api/cases/INV-1048/rerun")
    assert response.status_code == 200
    assert response.json()["status"] == "needs_review"
    assert client.post("/api/cases/INV-1046/rerun").status_code == 409


def test_event_replay_is_idempotent(client):
    raw = {**SAMPLE_INTAKES[0], "event_id": "supplier-event-1"}
    first = client.post("/api/cases", json=raw).json()
    second = client.post("/api/cases", json=raw).json()
    assert first["id"] == second["id"]
    changed = {**raw, "profile": "summit"}
    assert client.post("/api/cases", json=changed).status_code == 409


def test_document_ingestion_and_filtered_retrieval(client):
    body = "Freight fees above the purchase order amount require an operations review."
    response = client.post("/api/documents", json={"title": "Freight policy", "category": "operations", "body": body})
    assert response.status_code == 201
    assert any(d["title"] == "Freight policy" for d in client.get("/api/documents").json())
    app = client.app
    with app.state.db.sessions() as session:
        hits = app.state.retrieval.search(session, "freight fees operations review", category="operations")
    assert hits and all(h["category"] == "operations" for h in hits)
    assert hits[0]["title"] == "Freight policy"


def test_evaluation_is_repeatable_and_reports_measured_values(client):
    first = client.post("/api/evaluations/run").json()
    second = client.post("/api/evaluations/run").json()
    assert len(first["cases"]) == 8
    assert first["retrieval"] == second["retrieval"]
    assert first["workflow"]["outcome_accuracy"] == 1
    assert all(0 <= value <= 1 for value in first["retrieval"].values())
    assert first["retrieval"]["reranked_top1"] >= 0.75
    assert client.get("/api/evaluations/latest").json()["retrieval"] == first["retrieval"]


def test_chunks_preserve_content_and_overlap():
    body = " ".join("word" + str(i) for i in range(200))
    chunks = split_text(body, size=100, overlap=20)
    assert len(chunks) > 1
    assert chunks[0].split()[-1] in chunks[1].split()


def test_reference_rate_retries_transient_failure():
    attempts = []
    def respond(request):
        attempts.append(request)
        if len(attempts) == 1:
            return httpx.Response(503)
        return httpx.Response(200, json={"base": "USD", "quote": "EUR", "date": "2026-12-18", "rate": 0.9})
    result = reference_rate(httpx.MockTransport(respond))
    assert len(attempts) == 2
    assert result["rate"] == 0.9


def test_public_award_connector_maps_search_contract():
    def respond(request):
        body = json.loads(request.content)
        assert body["filters"]["award_type_codes"] == ["A", "B", "C", "D"]
        assert "Award ID" in body["fields"]
        return httpx.Response(200, json={"results": [{"Award ID": "example"}]})
    assert public_awards(httpx.MockTransport(respond)) == [{"Award ID": "example"}]


def test_automation_intake_contract(client):
    root = Path(__file__).resolve().parents[2]
    payload = json.loads((root / "automation" / "example-intake.json").read_text(encoding="utf-8"))
    workflow = json.loads((root / "automation" / "intake.json").read_text(encoding="utf-8"))
    assert workflow["nodes"][0]["type"] == "n8n-nodes-base.webhook"
    assert workflow["nodes"][1]["retryOnFail"] is True
    first = client.post("/api/cases", json=payload).json()
    second = client.post("/api/cases", json=payload).json()
    assert first["id"] == second["id"]


def test_numeric_support_proxy_flags_unseen_numbers():
    assert numeric_claim_support("Variance is 6.3%", "Variance is 6.3%") == 1
    assert numeric_claim_support("Variance is 99%", "Variance is 6.3%") == 0


def test_model_adapter_reports_usage_and_validates_citations(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-only")
    citation = {"id": "price:0", "excerpt": "Price tolerance is 2 percent."}
    def response(*args, **kwargs):
        return httpx.Response(200, request=httpx.Request("POST", "https://example.com"),
            json={"choices": [{"message": {"content": '{"explanation":"Review the price.","citation_ids":["price:0"]}'}}],
                  "usage": {"prompt_tokens": 20, "completion_tokens": 10}})
    monkeypatch.setattr(httpx, "post", response)
    result = explain_with_model({}, [{"detail": "Price differs."}], [citation])
    assert result["mode"] == "openai"
    assert result["tokens"] == 30


def test_model_failure_uses_local_explanation(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-only")
    def fail(*args, **kwargs):
        raise httpx.ConnectError("offline")
    monkeypatch.setattr(httpx, "post", fail)
    result = explain_with_model({}, [{"detail": "Price differs."}], [{"id": "price:0"}])
    assert result["mode"] == "local_fallback"
    assert result["explanation"] == "Price differs."
