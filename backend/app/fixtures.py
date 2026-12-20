"""Synthetic policies and invoices for a repeatable demonstration."""

POLICIES = [
    ("price", "Unit price tolerance", "matching", "Compare invoice unit price against the purchase order unit price. Harbor allows a price variance of 2 percent. Summit allows 1 percent. A larger variance requires a reviewer to approve or reject the exception."),
    ("quantity", "Received quantity policy", "receipts", "Invoice quantity must not exceed the quantity received on the goods receipt. If more units are billed than received, send the case to human review and request a corrected invoice or receipt."),
    ("duplicate", "Duplicate invoice handling", "exceptions", "An invoice reference already present for the same vendor is a possible duplicate. Hold the duplicate for a human reviewer before any posting."),
    ("currency", "Currency consistency", "matching", "The invoice currency must match the purchase order currency. When currencies differ, a reviewer must verify the agreement and request a corrected invoice."),
    ("missing", "Missing invoice fields", "operations", "An invoice without a reference, vendor, purchase order, quantity, unit price, currency, or total needs manual review. Request the missing fields before processing."),
    ("total", "Invoice arithmetic", "matching", "Invoice total should equal billed quantity multiplied by invoice unit price. A difference above the configured rounding tolerance requires review. Check freight and tax separately when applicable."),
    ("vendor", "Vendor identity and PO reference", "matching", "Invoice vendor and purchase order reference must correspond to the purchase order. A mismatched vendor or purchase order reference requires human review."),
    ("approval", "Review and resolution", "operations", "A reviewer records a reason when approving or rejecting an invoice exception. An approved decision is recorded for downstream accounting follow-up. Rejected cases return to the supplier for correction."),
]


def make_intake(number, vendor, po, qty, price, received, invoice_qty=None, invoice_price=None, profile="harbor"):
    iq = qty if invoice_qty is None else invoice_qty
    ip = price if invoice_price is None else invoice_price
    return {
        "invoice_text": (
            f"Invoice: INV-{number}\nVendor: {vendor}\nPO: {po}\nCurrency: USD\n"
            f"Quantity: {iq}\nUnit price: {ip:.2f}\nTotal: {iq * ip:.2f}"
        ),
        "purchase_order": {
            "reference": po, "vendor": vendor, "currency": "USD", "quantity": qty,
            "unit_price": price, "received_quantity": received,
        },
        "profile": profile,
    }


SAMPLE_INTAKES = [
    make_intake(1048, "Northstar Components", "PO-4821", 120, 48, 120, invoice_price=51),
    make_intake(1047, "Meridian Packaging", "PO-4819", 200, 12, 180),
    make_intake(1046, "Atlas Industrial", "PO-4816", 80, 72.5, 80),
    make_intake(1045, "Westbridge Supply", "PO-4813", 50, 34, 50, invoice_price=35.5),
    make_intake(1044, "Cedar Materials", "PO-4810", 300, 8.25, 300),
    make_intake(1043, "Northstar Components", "PO-4807", 90, 24, 90, invoice_price=24.2),
    make_intake(1042, "Meridian Packaging", "PO-4804", 100, 16, 92),
    make_intake(1041, "Atlas Industrial", "PO-4801", 40, 110, 40),
]

# Training queries are separate from the held-out evaluation queries.
TRAIN_QUERIES = [
    ("supplier raised the unit price above the purchase order tolerance", "price"),
    ("invoice price variance exceeds allowed percentage", "price"),
    ("billed units exceed goods receipt quantity", "quantity"),
    ("quantity delivered is less than quantity invoiced", "quantity"),
    ("same invoice reference appears twice for vendor", "duplicate"),
    ("duplicate supplier invoice should be held", "duplicate"),
    ("invoice is in euros but purchase order is in dollars", "currency"),
    ("different currency on invoice and purchase order", "currency"),
    ("invoice missing required fields and total", "missing"),
    ("no invoice reference was supplied", "missing"),
    ("quantity times unit price differs from total", "total"),
    ("invoice arithmetic total does not add up", "total"),
    ("supplier name and PO reference do not match", "vendor"),
    ("reviewer records approval reason for an exception", "approval"),
    ("the supplier charged a different rate than the agreed price", "price"),
    ("a unit cost increase is outside the percentage threshold", "price"),
    ("check the price difference against the allowed variance", "price"),
    ("the billed quantity is higher than the goods receipt", "quantity"),
    ("some units were not delivered but were billed", "quantity"),
    ("compare the number received with the number invoiced", "quantity"),
    ("check whether the invoice number was previously submitted", "duplicate"),
    ("the same vendor sent an invoice twice", "duplicate"),
    ("hold a repeated invoice for duplicate review", "duplicate"),
    ("the supplier used a different monetary denomination", "currency"),
    ("invoice currency is inconsistent with the order currency", "currency"),
    ("compare the currency codes on both documents", "currency"),
    ("the invoice is incomplete and needs required fields", "missing"),
    ("the supplier omitted the invoice reference and total", "missing"),
    ("request a document with all mandatory fields filled in", "missing"),
    ("the extended amount does not equal units times rate", "total"),
    ("recalculate the invoice total from quantity and unit cost", "total"),
    ("the invoice line arithmetic has a rounding discrepancy", "total"),
    ("the supplier identity differs from the purchase order", "vendor"),
    ("check the vendor name and order identifier", "vendor"),
    ("the invoice references the wrong purchase order", "vendor"),
    ("an analyst needs to record a decision on the exception", "approval"),
    ("after review the case is rejected for correction", "approval"),
    ("record the reason for approving the exception", "approval"),
]

GOLDEN_QUERIES = [
    ("The supplier billed 51 per unit against an order price of 48. What policy applies?", "price"),
    ("Only 180 of 200 billed units arrived. Which rule applies?", "quantity"),
    ("A second invoice from the same vendor uses the same reference.", "duplicate"),
    ("The invoice is EUR while its purchase order is USD.", "currency"),
    ("The invoice has no total or invoice number.", "missing"),
    ("The total is 400 but 5 units at 50 should be 250.", "total"),
    ("The supplier name and PO number are different from the order.", "vendor"),
    ("A reviewer wants to reject the case and record a reason.", "approval"),
]
