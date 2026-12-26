# Endpoint: https://www.amazon.jobs/en/search.json
# Public, unauthenticated, documented-by-behavior search API used by the
# amazon.jobs site itself. result_limit=100 caps one request, so sort=recent keeps the newest postings.
# Verified live (2026-07): fields id_icims, job_path, title, normalized_location,
# posted_date all present and stable.
from datetime import datetime, timezone

import requests

from .base import HEADERS, Job, strip_html

SEARCH_URL = "https://www.amazon.jobs/en/search.json"
BASE_URL = "https://www.amazon.jobs"


def _normalize_posted_date(raw: str | None) -> str | None:
    # Amazon returns a human string like "October 27, 2025", not ISO --
    # normalize to ISO here so filters.py can parse it uniformly regardless
    # of which connector a job came from.
    if not raw:
        return None
    try:
        return datetime.strptime(raw, "%B %d, %Y").replace(tzinfo=timezone.utc).isoformat()
    except ValueError:
        return None


def _description(raw: dict) -> str | None:
    parts = [raw.get("description"), raw.get("basic_qualifications"), raw.get("preferred_qualifications")]
    combined = " ".join(p for p in parts if p)
    return strip_html(combined) if combined else None


def normalize(raw: dict) -> Job:
    return Job(
        job_id=f"amazon_{raw['id_icims']}",
        title=raw["title"],
        company="Amazon",
        url=f"{BASE_URL}{raw['job_path']}",
        location=raw.get("normalized_location"),
        posted_date=_normalize_posted_date(raw.get("posted_date")),
        description=_description(raw),
    )


def fetch(params: dict) -> list[Job]:
    query = params.get("query", "data")
    category = params.get("category", ["business-intelligence", "data-science", "database-administration"])
    r = requests.get(
        SEARCH_URL,
        params={
            "base_query": query,
            "normalized_country_code[]": "USA",
            "category[]": category,
            "result_limit": 100,
            "sort": "recent",
        },
        headers=HEADERS,
        timeout=15,
    )
    r.raise_for_status()
    return [normalize(j) for j in r.json().get("jobs", [])]
