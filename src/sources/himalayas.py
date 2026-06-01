"""Himalayas API client — free, no auth, remote jobs including India."""

import logging
import time
from typing import Any

import requests

logger = logging.getLogger(__name__)

HIMALAYAS_SEARCH_URL = "https://himalayas.app/jobs/api/search"

# Search queries for SAM/ITAM roles
HIMALAYAS_QUERIES = [
    "software asset manager",
    "IT asset manager",
    "SAM manager",
    "license compliance",
    "ITAM",
    "Flexera",
    "license management",
]


def _parse_job(raw: dict[str, Any]) -> dict[str, Any] | None:
    """Convert Himalayas job to our normalized schema."""
    title = raw.get("title", "").strip()
    company = raw.get("companyName", "").strip()
    url = raw.get("applicationLink") or raw.get("url") or ""
    description = raw.get("excerpt", "") or raw.get("description", "")
    location_restrictions = raw.get("locationRestrictions", [])
    location = ", ".join(location_restrictions) if location_restrictions else "Remote"
    published = raw.get("pubDate", "")

    if not title or not url:
        return None

    # Clean HTML from description
    if "<" in description:
        from bs4 import BeautifulSoup
        description = BeautifulSoup(description, "lxml").get_text(strip=True)[:500]

    return {
        "title": title,
        "company": company,
        "location": location,
        "url": url,
        "source": "Himalayas",
        "posted": published,
        "description": description,
    }


def fetch_jobs(max_queries: int = 5) -> list[dict[str, Any]]:
    """Search Himalayas for remote SAM/ITAM jobs."""
    all_jobs: list[dict[str, Any]] = []

    for query in HIMALAYAS_QUERIES[:max_queries]:
        try:
            resp = requests.get(
                HIMALAYAS_SEARCH_URL,
                params={
                    "q": query,
                    "sort": "recent",
                    "page": "1",
                },
                timeout=30,
            )
            resp.raise_for_status()
            data = resp.json()

            jobs_list = data.get("jobs", [])
            for raw in jobs_list:
                job = _parse_job(raw)
                if job:
                    all_jobs.append(job)

            logger.info("Himalayas query '%s': %d results", query, len(jobs_list))
            time.sleep(0.5)

        except requests.RequestException as e:
            logger.error("Himalayas query '%s' failed: %s", query, e)
            continue

    return all_jobs
