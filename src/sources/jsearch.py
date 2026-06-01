"""JSearch API client — fetches jobs aggregated from Google for Jobs."""

import logging
import time
from typing import Any

import requests

from src.config import JSEARCH_API_KEY, JSEARCH_BASE_URL, JSEARCH_QUERIES

logger = logging.getLogger(__name__)

HEADERS = {
    "x-rapidapi-key": JSEARCH_API_KEY,
    "x-rapidapi-host": "jsearch.p.rapidapi.com",
}


def _parse_job(raw: dict[str, Any]) -> dict[str, Any] | None:
    """Convert a JSearch raw result into our normalized schema."""
    title = raw.get("job_title", "").strip()
    company = raw.get("employer_name", "").strip()
    url = raw.get("job_apply_link") or raw.get("job_google_link") or raw.get("job_link") or ""

    if not title or not url:
        return None

    location_parts = [
        raw.get("job_city"),
        raw.get("job_state"),
        raw.get("job_country"),
    ]
    location = ", ".join(p for p in location_parts if p) or raw.get("job_location", "")

    posted = raw.get("job_posted_at_datetime_utc") or raw.get("job_posted_at_timestamp")

    description = raw.get("job_description", "")

    return {
        "title": title,
        "company": company,
        "location": location,
        "url": url,
        "source": "JSearch (Google for Jobs)",
        "posted": posted,
        "description": description,
    }


def fetch_jobs(max_results_per_query: int = 25) -> list[dict[str, Any]]:
    """Run all configured queries and return normalized job listings."""
    if not JSEARCH_API_KEY:
        logger.warning("JSEARCH_API_KEY not set — skipping JSearch source")
        return []

    all_jobs: list[dict[str, Any]] = []

    for query in JSEARCH_QUERIES:
        try:
            resp = requests.get(
                f"{JSEARCH_BASE_URL}/search",
                headers=HEADERS,
                params={
                    "query": query,
                    "page": "1",
                    "num_pages": "1",
                    "date_posted": "week",
                    "results_per_page": str(max_results_per_query),
                },
                timeout=30,
            )
            resp.raise_for_status()
            data = resp.json().get("data", [])

            for raw in data:
                job = _parse_job(raw)
                if job:
                    all_jobs.append(job)

            logger.info("JSearch query '%s': %d results", query, len(data))
            time.sleep(0.5)  # gentle rate limit

        except requests.RequestException as e:
            logger.error("JSearch query '%s' failed: %s", query, e)
            continue

    return all_jobs
