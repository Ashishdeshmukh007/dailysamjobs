"""Google Search scraper — finds job listings across Naukri, Indeed, Glassdoor, etc."""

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

GOOGLE_SEARCH_URL = "https://www.google.com/search"

# Google search queries designed to surface job listings from multiple platforms
GOOGLE_JOB_QUERIES = [
    # Pune-focused
    'site:naukri.com "software asset manager" Pune',
    'site:naukri.com "IT asset manager" Pune',
    'site:indeed.com "software asset manager" Pune',
    'site:indeed.com "IT asset manager" Pune',
    '"software asset manager" Pune job apply',
    '"IT asset manager" Pune job apply',
    '"SAM manager" Pune job',
    '"license compliance manager" Pune job',
    # India remote
    'site:naukri.com "software asset manager" remote India',
    'site:indeed.com "software asset manager" remote India',
    '"software asset manager" remote India job apply',
    '"IT asset manager" remote India job',
    # Broader India
    '"software asset management" India job 2026',
    '"IT asset management" India job 2026',
    '"Flexera" "software asset" India job',
    '"ServiceNow SAM" India job -developer -implementation',
    # Global remote
    '"software asset manager" remote job apply 2026',
    '"IT asset manager" remote job apply 2026',
]

# DuckDuckGo as fallback (less aggressive blocking)
DDG_SEARCH_URL = "https://html.duckduckgo.com/html/"


def _get_headers() -> dict[str, str]:
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
    }


def _parse_google_result(result: Any) -> dict[str, Any] | None:
    """Extract job info from a Google search result."""
    try:
        title_el = result.select_one("h3")
        title = title_el.get_text(strip=True) if title_el else None

        link_el = result.select_one("a")
        url = link_el["href"] if link_el and link_el.get("href") else None

        snippet_el = result.select_one("div.VwiC3b, span.aCOpRe, div[data-sncf], div[data-sokoban-container]")
        snippet = snippet_el.get_text(strip=True) if snippet_el else ""

        if not title or not url or url.startswith("/"):
            return None

        # Skip non-job results
        if not any(kw in url.lower() + title.lower() + snippet.lower() for kw in [
            "job", "career", "hiring", "apply", "recruit", " vacancy", "position"
        ]):
            return None

        # Determine source platform
        source = "Google Search"
        url_lower = url.lower()
        if "naukri.com" in url_lower:
            source = "Naukri (via Google)"
        elif "indeed.com" in url_lower:
            source = "Indeed (via Google)"
        elif "glassdoor" in url_lower:
            source = "Glassdoor (via Google)"
        elif "linkedin.com" in url_lower:
            source = "LinkedIn (via Google)"
        elif "flexera" in url_lower or "servicenow" in url_lower:
            source = "Company Page (via Google)"

        # Try to extract company from title
        company = ""
        for sep in [" - ", " | ", " at ", " @ ", " — "]:
            if sep in title:
                parts = title.split(sep)
                if len(parts) >= 2:
                    title = parts[0].strip()
                    company = parts[-1].strip()
                    break

        # Clean up title
        for noise in ["Apply Now", "Apply", "Quick Apply", "| Naukri.com", "| Indeed.com"]:
            title = title.replace(noise, "").strip()
            company = company.replace(noise, "").strip()

        return {
            "title": title,
            "company": company,
            "location": "",
            "url": url,
            "source": source,
            "posted": "",
            "description": snippet,
        }
    except Exception:
        return None


def _parse_ddg_result(result: Any) -> dict[str, Any] | None:
    """Extract job info from a DuckDuckGo search result."""
    try:
        title_el = result.select_one("a.result__a, a.result__title")
        title = title_el.get_text(strip=True) if title_el else None

        url = ""
        if title_el and title_el.get("href"):
            href = title_el["href"]
            # DuckDuckGo wraps URLs in redirect
            if "uddg=" in href:
                from urllib.parse import unquote, urlparse, parse_qs
                parsed = parse_qs(urlparse(href).query)
                url = unquote(parsed.get("uddg", [""])[0])
            else:
                url = href

        snippet_el = result.select_one("a.result__snippet, div.result__snippet")
        snippet = snippet_el.get_text(strip=True) if snippet_el else ""

        if not title or not url:
            return None

        # Skip non-job results
        if not any(kw in url.lower() + title.lower() + snippet.lower() for kw in [
            "job", "career", "hiring", "apply", "recruit", " vacancy", "position"
        ]):
            return None

        source = "DuckDuckGo Search"
        url_lower = url.lower()
        if "naukri.com" in url_lower:
            source = "Naukri (via DuckDuckGo)"
        elif "indeed.com" in url_lower:
            source = "Indeed (via DuckDuckGo)"
        elif "glassdoor" in url_lower:
            source = "Glassdoor (via DuckDuckGo)"
        elif "linkedin.com" in url_lower:
            source = "LinkedIn (via DuckDuckGo)"

        company = ""
        for sep in [" - ", " | ", " at ", " @ ", " — "]:
            if sep in title:
                parts = title.split(sep)
                if len(parts) >= 2:
                    title = parts[0].strip()
                    company = parts[-1].strip()
                    break

        for noise in ["Apply Now", "Apply", "Quick Apply", "| Naukri.com", "| Indeed.com"]:
            title = title.replace(noise, "").strip()
            company = company.replace(noise, "").strip()

        return {
            "title": title,
            "company": company,
            "location": "",
            "url": url,
            "source": source,
            "posted": "",
            "description": snippet,
        }
    except Exception:
        return None


def _search_google(session: requests.Session, query: str) -> list[dict[str, Any]]:
    """Run a single Google search and return parsed results."""
    try:
        resp = session.get(
            GOOGLE_SEARCH_URL,
            params={"q": query, "num": "10", "hl": "en"},
            headers=_get_headers(),
            timeout=30,
        )
        if resp.status_code == 429:
            logger.warning("Google rate limited")
            return []
        resp.raise_for_status()

        soup = BeautifulSoup(resp.text, "lxml")
        # Try multiple selectors
        results = soup.select("div.g, div[data-sokoban-container], div.tF2Cxc, div.MjjYud")
        if not results:
            # Fallback: find all h3 tags and work backwards
            results = []
            for h3 in soup.select("h3"):
                parent = h3.find_parent("div", class_=True)
                if parent:
                    results.append(parent)

        jobs = []
        for result in results:
            job = _parse_google_result(result)
            if job:
                jobs.append(job)
        return jobs

    except requests.RequestException as e:
        logger.error("Google search failed: %s", e)
        return []


def _search_ddg(session: requests.Session, query: str) -> list[dict[str, Any]]:
    """Run a DuckDuckGo search as fallback."""
    try:
        resp = session.post(
            DDG_SEARCH_URL,
            data={"q": query, "b": ""},
            headers=_get_headers(),
            timeout=30,
        )
        if resp.status_code != 200:
            return []

        soup = BeautifulSoup(resp.text, "lxml")
        results = soup.select("div.result")
        jobs = []
        for result in results:
            job = _parse_ddg_result(result)
            if job:
                jobs.append(job)
        return jobs

    except requests.RequestException as e:
        logger.debug("DuckDuckGo search failed: %s", e)
        return []


def fetch_jobs(max_queries: int = 12) -> list[dict[str, Any]]:
    """Run Google/DuckDuckGo searches and extract job listings."""
    session = requests.Session()
    all_jobs: list[dict[str, Any]] = []

    queries = GOOGLE_JOB_QUERIES[:max_queries]

    for i, query in enumerate(queries):
        # Try Google first
        jobs = _search_google(session, query)

        # If Google returned nothing, try DuckDuckGo
        if not jobs:
            jobs = _search_ddg(session, query)
            if jobs:
                logger.info("DDG fallback query %d/%d '%s': %d results", i + 1, len(queries), query[:50], len(jobs))

        all_jobs.extend(jobs)

        if jobs:
            logger.info("Search query %d/%d '%s': %d results", i + 1, len(queries), query[:50], len(jobs))

        # Rate limit: 5-10 second delay
        time.sleep(random.uniform(5, 10))

    return all_jobs
