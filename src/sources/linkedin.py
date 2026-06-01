"""LinkedIn Guest API scraper — fetches jobs from LinkedIn's public endpoints."""

import logging
import random
import re
import time
from typing import Any
from urllib.parse import urlencode

import requests
from bs4 import BeautifulSoup

from src.config import (
    LINKEDIN_GUEST_API,
    LINKEDIN_SEARCH_URL,
    SEARCH_QUERIES,
    USER_AGENTS,
)

logger = logging.getLogger(__name__)

# LinkedIn geoIds for common locations (avoids guesswork)
GEO_IDS = {
    "pune, maharashtra, india": "104500069",  # Pune, Maharashtra
    "pune": "104500069",
    "india": "102890719",
    "maharashtra": "104500069",
}

LINKEDIN_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "same-origin",
}


def _get_headers() -> dict[str, str]:
    """Return headers with a random User-Agent."""
    headers = LINKEDIN_HEADERS.copy()
    headers["User-Agent"] = random.choice(USER_AGENTS)
    return headers


def _parse_job_card(card: Any) -> dict[str, Any] | None:
    """Extract job data from a LinkedIn search result card."""
    try:
        title_el = card.select_one("h3.base-search-card__title")
        title = title_el.get_text(strip=True) if title_el else None

        company_el = card.select_one("h4.base-search-card__subtitle a, a.hidden-nested-link")
        company = company_el.get_text(strip=True) if company_el else None

        location_el = card.select_one("span.job-search-card__location")
        location = location_el.get_text(strip=True) if location_el else ""

        link_el = card.select_one("a.base-card__full-link, a")
        url = link_el["href"].split("?")[0] if link_el and link_el.get("href") else None

        time_el = card.select_one("time")
        posted = time_el.get("datetime") if time_el else None

        if not title or not url:
            return None

        return {
            "title": title,
            "company": company or "",
            "location": location,
            "url": url,
            "source": "LinkedIn",
            "posted": posted,
            "description": "",  # description fetched separately if needed
        }
    except Exception:
        return None


def _fetch_search_page(
    session: requests.Session,
    keywords: str,
    location: str,
    start: int = 0,
) -> list[dict[str, Any]]:
    """Fetch one page of LinkedIn job search results."""
    params: dict[str, str] = {
        "keywords": keywords,
        "start": str(start),
        "position": "1",
        "pageNum": "0",
    }

    # Add geoId if we have a match
    location_lower = location.lower()
    for key, geo_id in GEO_IDS.items():
        if key in location_lower:
            params["geoId"] = geo_id
            break

    if location:
        params["location"] = location

    # Try guest API first (returns HTML fragments)
    try:
        resp = session.get(
            LINKEDIN_GUEST_API,
            params=params,
            headers=_get_headers(),
            timeout=30,
        )
        if resp.status_code == 200 and resp.text.strip():
            soup = BeautifulSoup(resp.text, "lxml")
            cards = soup.select("li")
            jobs = []
            for card in cards:
                job = _parse_job_card(card)
                if job:
                    jobs.append(job)
            if jobs:
                return jobs
    except requests.RequestException as e:
        logger.debug("LinkedIn guest API failed for '%s': %s", keywords, e)

    # Fallback: try the main search page
    try:
        resp = session.get(
            LINKEDIN_SEARCH_URL,
            params=params,
            headers=_get_headers(),
            timeout=30,
        )
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "lxml")
            cards = soup.select("div.base-card, li.result-card")
            jobs = []
            for card in cards:
                job = _parse_job_card(card)
                if job:
                    jobs.append(job)
            return jobs
    except requests.RequestException as e:
        logger.error("LinkedIn search failed for '%s': %s", keywords, e)

    return []


def fetch_jobs(max_pages_per_query: int = 2) -> list[dict[str, Any]]:
    """Run all configured queries and return normalized job listings."""
    session = requests.Session()
    all_jobs: list[dict[str, Any]] = []

    for keywords, location in SEARCH_QUERIES:
        for page in range(max_pages_per_query):
            start = page * 25
            jobs = _fetch_search_page(session, keywords, location, start)
            all_jobs.extend(jobs)

            if len(jobs) < 10:  # no more pages
                break

            # Rate limit: 3-7 second random delay
            time.sleep(random.uniform(3, 7))

        logger.info("LinkedIn query '%s' / '%s': total %d jobs", keywords, location, len(all_jobs))

    return all_jobs
