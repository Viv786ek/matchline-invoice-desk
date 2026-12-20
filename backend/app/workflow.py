import json
import os
import re
from decimal import Decimal
from pathlib import Path
from time import perf_counter

import httpx
from pydantic import ValidationError
from sqlalchemy import select

from .database import CaseRow
from .schemas import Explanation, Intake

PROMPT = (Path(__file__).resolve().parents[1] / "prompts" / "explain_v1.txt").read_text(encoding="utf-8")
PROFILE_TOLERANCE = {"harbor": 0.02, "summit": 0.01}


def parse_invoice(text: str) -> dict:
    aliases = {
        "reference": ["invoice", "invoice number", "invoice no"],
        "vendor": ["vendor", "supplier"],
        "po": ["po", "purchase order"],
        "currency": ["currency"],
        "quantity": ["quantity", "qty"],
        "unit_price": ["unit price", "price per unit"],
        "total": ["total", "invoice total"],
    }
    fields = {}
    for name, labels in aliases.items():
        pattern = r"^[ \t]*(?:" + "|".join(re.escape(label) for label in labels) + r")[ \t]*:[ \t]*(.*?)[ \t]*$"
        match = re.search(pattern, text, flags=re.IGNORECASE | re.MULTILINE)
        fields[name] = (match.group(1).strip() or None) if match else None
    for key in ("quantity", "unit_price", "total"):
        try:
            value = Decimal((fields[key] or "").replace(",", "").replace("$", ""))
            fields[key] = str(value) if value.is_finite() and value > 0 else None
        except Exception:
            fields[key] = None
    if fields["currency"]:
        fields["currency"] = fields["currency"].upper()
    return fields


def compare(fields: dict, intake: Intake, duplicate: bool) -> list[dict]:
    po = intake.purchase_order
    findings = []

    def add(code, label, detail, severity, query):
        findings.append({"code": code, "label": label, "detail": detail,
                         "severity": severity, "query": query})

    if any(value is None for value in fields.values()):
        missing = ", ".join(k.replace("_", " ") for k, v in fields.items() if v is None)
        add("missing", "Missing fields", f"Missing or invalid {missing}.", "high",
            "invoice missing required fields and total")
    if fields["vendor"] and fields["po"] and (
        fields["vendor"].casefold() != po.vendor.casefold() or
        fields["po"].casefold() != po.reference.casefold()
    ):
        add("vendor", "Order mismatch", "Vendor or PO reference differs from the order.", "high",
            "supplier name and PO reference do not match")
    if fields["currency"] and fields["currency"] != po.currency.upper():
        add("currency", "Currency mismatch", f"Invoice {fields['currency']} differs from order {po.currency}.",
            "high", "different currency on invoice and purchase order")
    if fields["quantity"] and Decimal(fields["quantity"]) > po.received_quantity:
        add("quantity", "Quantity mismatch",
            f"{fields['quantity']} billed, {po.received_quantity} received.", "high",
            "billed units exceed goods receipt quantity")
    if fields["unit_price"]:
        variance = abs(Decimal(fields["unit_price"]) - Decimal(str(po.unit_price))) / Decimal(str(po.unit_price))
        tolerance = Decimal(str(PROFILE_TOLERANCE[intake.profile]))
        if variance > tolerance:
            add("price", "Price variance",
                f"Unit price differs by {variance * 100:.1f}% (limit {tolerance * 100:.1f}%).",
                "medium", "supplier raised unit price above purchase order tolerance")
    if fields["quantity"] and fields["unit_price"] and fields["total"]:
        expected = Decimal(fields["quantity"]) * Decimal(fields["unit_price"])
        if abs(Decimal(fields["total"]) - expected) > Decimal("0.02"):
            add("total", "Total mismatch", f"Calculated total is {expected:.2f}.", "medium",
                "invoice arithmetic total does not add up")
    if duplicate:
        add("duplicate", "Possible duplicate", "This vendor and invoice reference already exist.",
            "high", "same invoice reference appears twice for vendor")
    return findings


def explain_with_model(fields, findings, citations, use_model=True):
    fallback = (" ".join(f["detail"] for f in findings) if findings else
                "The invoice matches the order and receipt within the configured tolerances.")
    key = os.getenv("OPENAI_API_KEY")
    if not key or not use_model:
        return {"explanation": fallback, "citation_ids": [c["id"] for c in citations],
                "mode": "local", "tokens": 0, "cost_usd": None}
    schema = {
        "type": "object", "properties": {
            "explanation": {"type": "string"},
            "citation_ids": {"type": "array", "items": {"type": "string"}},
        }, "required": ["explanation", "citation_ids"], "additionalProperties": False,
    }
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    try:
        response = httpx.post("https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}"},
            json={"model": model, "messages": [
                {"role": "system", "content": PROMPT},
                {"role": "user", "content": json.dumps({"invoice": fields, "findings": findings,
                                                       "policies": citations})},
            ], "response_format": {"type": "json_schema", "json_schema": {
                "name": "review_note", "strict": True, "schema": schema}}},
            timeout=25)
        response.raise_for_status()
        data = response.json()
        output = Explanation.model_validate_json(data["choices"][0]["message"]["content"])
        valid_ids = {c["id"] for c in citations}
        if not output.citation_ids or not set(output.citation_ids).issubset(valid_ids):
            raise ValueError("Model cited an unavailable policy")
        usage = data.get("usage", {})
        incoming, outgoing = usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)
        cost = None
        if os.getenv("MODEL_INPUT_USD_PER_M") and os.getenv("MODEL_OUTPUT_USD_PER_M"):
            cost = (incoming * float(os.environ["MODEL_INPUT_USD_PER_M"]) +
                    outgoing * float(os.environ["MODEL_OUTPUT_USD_PER_M"])) / 1_000_000
        return {**output.model_dump(), "mode": "openai", "tokens": incoming + outgoing,
                "cost_usd": cost}
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError, ValidationError):
        return {"explanation": fallback, "citation_ids": [c["id"] for c in citations],
                "mode": "local_fallback", "tokens": 0, "cost_usd": None}


def run_workflow(session, retrieval, intake: Intake, case_id: str, use_model=True) -> dict:
    started = perf_counter()
    fields = parse_invoice(intake.invoice_text)
    parsed_at = perf_counter()
    duplicate = False
    if fields["reference"] and fields["vendor"]:
        for row in session.scalars(select(CaseRow).where(CaseRow.id != case_id)):
            prior = row.result.get("invoice", {})
            if (str(prior.get("reference", "")).casefold() == fields["reference"].casefold()
                and str(prior.get("vendor", "")).casefold() == fields["vendor"].casefold()):
                duplicate = True
                break
    findings = compare(fields, intake, duplicate)
    compared_at = perf_counter()
    citations = []
    queries = [f["query"] for f in findings] or ["reviewer records approval reason for an exception"]
    for query in queries:
        matches = retrieval.search(session, query, top_k=1)
        if matches and matches[0]["id"] not in {c["id"] for c in citations}:
            citations.append(matches[0])
    retrieved_at = perf_counter()
    explanation = explain_with_model(fields, findings, citations, use_model=use_model)
    finished = perf_counter()
    return {
        "invoice": fields, "purchase_order": intake.purchase_order.model_dump(),
        "profile": intake.profile, "findings": findings, "citations": citations,
        "explanation": explanation["explanation"], "citation_ids": explanation["citation_ids"],
        "mode": explanation["mode"], "tokens": explanation["tokens"], "cost_usd": explanation["cost_usd"],
        "prompt_version": "explain_v1", "status": "needs_review" if findings else "ready",
        "severity": ("high" if any(f["severity"] == "high" for f in findings)
                     else "medium" if findings else "low"),
        "timings_ms": {"parse": round((parsed_at - started) * 1000, 1),
                       "match": round((compared_at - parsed_at) * 1000, 1),
                       "retrieve": round((retrieved_at - compared_at) * 1000, 1),
                       "explain": round((finished - retrieved_at) * 1000, 1),
                       "total": round((finished - started) * 1000, 1)},
    }
