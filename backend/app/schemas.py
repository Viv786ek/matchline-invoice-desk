from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class PurchaseOrder(BaseModel):
    reference: str = Field(min_length=1, max_length=80)
    vendor: str = Field(min_length=1, max_length=120)
    currency: str = Field(default="USD", min_length=3, max_length=3)
    quantity: int = Field(gt=0)
    unit_price: float = Field(gt=0)
    received_quantity: int = Field(ge=0)


class Intake(BaseModel):
    invoice_text: str = Field(min_length=10, max_length=12000)
    purchase_order: PurchaseOrder
    profile: Literal["harbor", "summit"] = "harbor"
    event_id: str | None = Field(default=None, min_length=1, max_length=100)


class Decision(BaseModel):
    decision: Literal["approve", "reject"]
    note: str = Field(min_length=3, max_length=1000)
    corrected_explanation: str | None = Field(default=None, max_length=1000)


class DocumentInput(BaseModel):
    title: str = Field(min_length=3, max_length=120)
    category: Literal["matching", "receipts", "exceptions", "operations"]
    body: str = Field(min_length=30, max_length=12000)


class Explanation(BaseModel):
    explanation: str
    citation_ids: list[str]


class CurrencyQuote(BaseModel):
    base: str
    date: str
    rates: dict[str, float]
