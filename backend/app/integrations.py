from datetime import date, timedelta
from time import sleep

import httpx


def reference_rate(transport=None):
    """Fetch an indicative USD/EUR reference rate, retrying transient failures once."""
    with httpx.Client(timeout=5, transport=transport) as client:
        for attempt in range(2):
            try:
                response = client.get("https://api.frankfurter.dev/v2/rate/usd/eur")
                if response.status_code >= 500 and attempt == 0:
                    sleep(0.15)
                    continue
                response.raise_for_status()
                data = response.json()
                return {"base": data["base"], "quote": data["quote"],
                        "date": data["date"], "rate": float(data["rate"]),
                        "source": "Frankfurter"}
            except httpx.TransportError:
                if attempt:
                    raise
                sleep(0.15)


def public_awards(transport=None):
    """Read a small page of public federal contract awards."""
    today = date.today()
    payload = {
        "filters": {
            "award_type_codes": ["A", "B", "C", "D"],
            "time_period": [{"start_date": (today - timedelta(days=365)).isoformat(),
                             "end_date": today.isoformat()}],
        },
        "fields": ["Award ID", "Recipient Name", "Award Amount", "Awarding Agency", "Start Date", "Description"],
        "limit": 5, "page": 1, "order": "desc", "sort": "Award Amount",
    }
    with httpx.Client(timeout=15, transport=transport) as client:
        response = client.post("https://api.usaspending.gov/api/v2/search/spending_by_award/", json=payload)
        response.raise_for_status()
        return response.json()["results"]
