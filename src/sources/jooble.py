"""Jooble API client — free API key, 70+ countries aggregator."""

import logging
import os
import time
from typing import Any

import requests

logger = logging.getLogger(__name__)

JOOBLE_API_KEY = os.environ.get("JOOBLE_API_KEY", "")
JOOBLE_API_URL = f"https://jooble.org/api/{JOOBLE_API_KEY}" if JOOBLE_API_KEY else ""

# Jooble search queries
JOOBLE_QUERIES = [
    {"keywords": "Software Asset Manager", "location": "Pune, India"},
    {"keywords": "IT Asset Manager", "location": "Pune, India"},
    {"keywords": "SAM Manager", "location": "India"},
    {"keywords": "License Compliance Manager", "location": "India"},
    {"keywords": "Software Asset Manager", "location": "Remote"},
    {"keywords": "IT Asset Manager", "location": "Remote"},
    {"keywords": "Flexera Analyst", "location": "India"},
    {"keywords": "ITAM Manager", "location": "India"},
]


def _parse_job(raw: dict[str, Any]) -> dict[str, Any] | None:
    """Convert Jooble job to our normalized schema."""
    title = raw.get("title", "").strip()
    company = raw.get("company", "").strip()
    url = raw.get("link") or raw.get("url") or ""
    location = raw.get("location", "") or ""
    snippet = raw.get("snippet", "") or ""
    posted = raw.get("updated") or raw.get("date") or ""

    if not title or not url:
        return None

    return {
        "title": title,
        "company": company,
        "location": location,
        "url": url,
        "source": "Jooble",
        "posted": posted,
        "description": snippet,
    }


def fetch_jobs(max_queries: int = 6) -> list[dict[str, Any]]:
    """Search Jooble for SAM/ITAM jobs."""
    if not JOOBLE_API_KEY:
        logger.warning("JOOBLE_API_KEY not set — skipping Jooble source")
        return []

    all_jobs: list[dict[str, Any]] = []

    for params in JOOBLE_QUERIES[:max_queries]:
        try:
            resp = requests.post(
                JOOBLE_API_URL,
                json={
                    "keywords": params["keywords"],
                    "location": params["location"],
                },
                headers={"Content-Type": "application/json"},
                timeout=30,
            )
            resp.raise_for_status()
            data = resp.json()

            jobs_list = data.get("jobs", [])
            for raw in jobs_list:
                job = _parse_job(raw)
                if job:
                    all_jobs.append(job)

            logger.info("Jooble query '%s': %d results", params["keywords"], len(jobs_list))
            time.sleep(0.5)

        except requests.RequestException as e:
            logger.error("Jooble query '%s' failed: %s", params["keywords"], e)
            continue

    return all_jobs
