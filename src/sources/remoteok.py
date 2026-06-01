"""RemoteOK API client — free, no auth, remote jobs worldwide."""

import logging
import time
from typing import Any

import requests

logger = logging.getLogger(__name__)

REMOTEOK_API_URL = "https://remoteok.com/api"

# RemoteOK uses tag-based filtering
# Tags relevant to SAM/ITAM: management, business, finance, consulting
SEARCH_TAGS = [
    "manager",
    "consultant",
    "compliance",
    "audit",
    "business-analyst",
    "operations",
]


def _parse_job(raw: dict[str, Any]) -> dict[str, Any] | None:
    """Convert RemoteOK job to our normalized schema."""
    title = raw.get("position", "").strip()
    company = raw.get("company", "").strip()
    url = raw.get("url") or ""
    location = raw.get("location", "") or "Remote"
    description = raw.get("description", "")
    posted = raw.get("date", "")

    if not title or not url:
        return None

    # RemoteOK URLs need company prefix
    if not url.startswith("http"):
        url = f"https://remoteok.com{url}"

    # Clean HTML from description
    if "<" in description:
        from bs4 import BeautifulSoup
        description = BeautifulSoup(description, "lxml").get_text(strip=True)[:500]

    return {
        "title": title,
        "company": company,
        "location": location,
        "url": url,
        "source": "RemoteOK",
        "posted": posted,
        "description": description,
    }


def fetch_jobs() -> list[dict[str, Any]]:
    """Fetch remote jobs from RemoteOK."""
    all_jobs: list[dict[str, Any]] = []

    try:
        # RemoteOK has a single endpoint that returns all recent remote jobs
        resp = requests.get(
            REMOTEOK_API_URL,
            headers={"Accept": "application/json"},
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()

        # First item is metadata, skip it
        if isinstance(data, list) and len(data) > 1:
            for raw in data[1:]:  # skip metadata
                job = _parse_job(raw)
                if job:
                    all_jobs.append(job)

        logger.info("RemoteOK: %d total remote jobs fetched", len(all_jobs))

    except requests.RequestException as e:
        logger.error("RemoteOK fetch failed: %s", e)

    return all_jobs
