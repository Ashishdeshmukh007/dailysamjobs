"""Adzuna API client — free tier, 12+ countries."""

import logging
import os
import time
from typing import Any

import requests

logger = logging.getLogger(__name__)

ADZUNA_APP_ID = os.environ.get("ADZUNA_APP_ID", "")
ADZUNA_APP_KEY = os.environ.get("ADZUNA_APP_KEY", "")

# Adzuna search queries (country + keywords)
ADZUNA_QUERIES = [
    {"country": "in", "keywords": "software asset manager", "location": "Pune"},
    {"country": "in", "keywords": "IT asset manager", "location": "Pune"},
    {"country": "in", "keywords": "SAM manager", "location": ""},
    {"country": "in", "keywords": "license compliance", "location": ""},
    {"country": "in", "keywords": "software asset manager", "location": "Remote"},
    {"country": "in", "keywords": "Flexera", "location": ""},
    {"country": "in", "keywords": "ITAM", "location": ""},
]


def _parse_job(raw: dict[str, Any]) -> dict[str, Any] | None:
    """Convert Adzuna job to our normalized schema."""
    title = raw.get("title", "").strip()
    company = raw.get("company", {}).get("display_name", "").strip() if isinstance(raw.get("company"), dict) else ""
    url = raw.get("redirect_url") or ""
    location = raw.get("location", {}).get("display_name", "") if isinstance(raw.get("location"), dict) else ""
    description = raw.get("description", "")
    posted = raw.get("created") or raw.get("date") or ""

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
        "source": "Adzuna",
        "posted": posted,
        "description": description,
    }


def fetch_jobs(max_queries: int = 5) -> list[dict[str, Any]]:
    """Search Adzuna for SAM/ITAM jobs."""
    if not ADZUNA_APP_ID or not ADZUNA_APP_KEY:
        logger.warning("ADZUNA_APP_ID or ADZUNA_APP_KEY not set — skipping Adzuna source")
        return []

    all_jobs: list[dict[str, Any]] = []

    for params in ADZUNA_QUERIES[:max_queries]:
        try:
            country = params["country"]
            resp = requests.get(
                f"https://api.adzuna.com/v1/api/jobs/{country}/search/1",
                params={
                    "app_id": ADZUNA_APP_ID,
                    "app_key": ADZUNA_APP_KEY,
                    "results_per_page": "50",
                    "what": params["keywords"],
                    "where": params.get("location", ""),
                    "content-type": "application/json",
                },
                timeout=30,
            )
            resp.raise_for_status()
            data = resp.json()

            jobs_list = data.get("results", [])
            for raw in jobs_list:
                job = _parse_job(raw)
                if job:
                    all_jobs.append(job)

            logger.info("Adzuna query '%s in %s': %d results",
                       params["keywords"], params.get("location", country), len(jobs_list))
            time.sleep(0.5)

        except requests.RequestException as e:
            logger.error("Adzuna query failed: %s", e)
            continue

    return all_jobs
