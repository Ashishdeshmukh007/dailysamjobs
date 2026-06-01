"""Indeed job scraper — uses Google to find Indeed listings (direct scraping often blocked)."""

import logging
import random
import re
import time
from typing import Any
from urllib.parse import quote_plus

import requests
from bs4 import BeautifulSoup

from src.config import USER_AGENTS

logger = logging.getLogger(__name__)

# Instead of scraping Indeed directly (which blocks datacenter IPs),
# we use Google to find Indeed job listings
INDEED_GOOGLE_QUERIES = [
    'site:indeed.com "software asset manager" Pune',
    'site:indeed.com "IT asset manager" Pune',
    'site:indeed.com "SAM manager" India',
    'site:indeed.com "license compliance" India',
    'site:indeed.com "software asset manager" remote',
    'site:indeed.com "IT asset manager" remote',
    'site:indeed.com "Flexera" India',
    'site:indeed.com "ITAM" India',
]


def _get_headers() -> dict[str, str]:
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }


def _parse_indeed_from_google(result: Any) -> dict[str, Any] | None:
    """Extract Indeed job info from a Google search result."""
    try:
        title_el = result.select_one("h3")
        title = title_el.get_text(strip=True) if title_el else None

        link_el = result.select_one("a")
        url = link_el["href"] if link_el and link_el.get("href") else None

        snippet_el = result.select_one("div.VwiC3b, span.aCOpRe")
        snippet = snippet_el.get_text(strip=True) if snippet_el else ""

        if not title or not url or "indeed.com" not in url.lower():
            return None

        # Clean title - remove " | Indeed.com" etc
        for noise in [" - Indeed.com", " | Indeed.com", "- Indeed", "| Indeed"]:
            title = title.replace(noise, "").strip()

        # Extract company from snippet or title
        company = ""
        if " - " in title:
            parts = title.split(" - ")
            title = parts[0].strip()
            if len(parts) > 1:
                company = parts[1].strip()

        return {
            "title": title,
            "company": company,
            "location": "",
            "url": url,
            "source": "Indeed (via Google)",
            "posted": "",
            "description": snippet,
        }
    except Exception:
        return None


def fetch_jobs(max_queries: int = 6) -> list[dict[str, Any]]:
    """Find Indeed jobs via Google search."""
    session = requests.Session()
    all_jobs: list[dict[str, Any]] = []

    queries = INDEED_GOOGLE_QUERIES[:max_queries]

    for i, query in enumerate(queries):
        try:
            resp = session.get(
                "https://www.google.com/search",
                params={"q": query, "num": "10", "hl": "en"},
                headers=_get_headers(),
                timeout=30,
            )
            if resp.status_code == 429:
                logger.warning("Google rate limited on Indeed query %d", i)
                break
            resp.raise_for_status()

            soup = BeautifulSoup(resp.text, "lxml")
            results = soup.select("div.g, div[data-sokoban-container]")

            for result in results:
                job = _parse_indeed_from_google(result)
                if job:
                    all_jobs.append(job)

            logger.info("Indeed via Google query %d/%d: %d results", i + 1, len(queries), len(results))
            time.sleep(random.uniform(5, 10))

        except requests.RequestException as e:
            logger.error("Indeed Google search failed for query %d: %s", i, e)
            continue

    return all_jobs
