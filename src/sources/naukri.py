"""Naukri.com job scraper — fetches from Naukri's public search."""

import logging
import random
import re
import time
from typing import Any

import requests
from bs4 import BeautifulSoup

from src.config import USER_AGENTS

logger = logging.getLogger(__name__)

NAUKRI_SEARCH_URL = "https://www.naukri.com/jobapi/v3/search"

# Naukri search queries
NAUKRI_QUERIES = [
    {"keyword": "software asset manager", "location": "Pune"},
    {"keyword": "IT asset manager", "location": "Pune"},
    {"keyword": "SAM manager", "location": "Pune"},
    {"keyword": "license compliance", "location": "Pune"},
    {"keyword": "software asset manager", "location": "India"},
    {"keyword": "IT asset manager", "location": "India"},
    {"keyword": "software asset manager", "location": "Remote"},
    {"keyword": "Flexera", "location": "India"},
    {"keyword": "ITAM", "location": "Pune"},
    {"keyword": "license optimization", "location": "India"},
]


def _get_headers() -> dict[str, str]:
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "appid": "109",
        "systemid": "Naukricom",
    }


def _parse_naukri_job(job_data: dict) -> dict[str, Any] | None:
    """Parse a single Naukri job from API JSON response."""
    try:
        title = job_data.get("title", "").strip()
        company = job_data.get("companyName", "").strip()
        location = job_data.get("placeholders", {}).get("location", "") or ""
        url = job_data.get("jobDetailUrl", "") or ""
        posted = job_data.get("footerPlaceholderLabel", "") or ""
        description = job_data.get("jobDescription", "") or ""

        # Clean HTML from description
        if description:
            description = BeautifulSoup(description, "lxml").get_text(strip=True)[:500]

        # Build URL if not present
        if not url and job_data.get("jobId"):
            url = f"https://www.naukri.com/jobapi/v3/job/{job_data['jobId']}"

        if not title or not url:
            return None

        # Extract location from placeholders if not in main field
        if not location and job_data.get("placeholders"):
            for ph in job_data["placeholders"]:
                if ph.get("type") == "location":
                    location = ph.get("label", "")
                    break

        return {
            "title": title,
            "company": company,
            "location": location,
            "url": url,
            "source": "Naukri",
            "posted": posted,
            "description": description,
        }
    except Exception:
        return None


def _parse_naukri_html(html: str) -> list[dict[str, Any]]:
    """Fallback: parse Naukri HTML search results."""
    jobs = []
    soup = BeautifulSoup(html, "lxml")

    cards = soup.select("div[data-job-id], article.data-card, div.srp-card")

    for card in cards:
        try:
            title_el = card.select_one("a.title, h2 a, a[title]")
            title = title_el.get_text(strip=True) if title_el else ""
            url = title_el["href"] if title_el and title_el.get("href") else ""
            if url and not url.startswith("http"):
                url = f"https://www.naukri.com{url}"

            company_el = card.select_one("a.subTitle, span.companyName, div.companyInfo a")
            company = company_el.get_text(strip=True) if company_el else ""

            location_el = card.select_one("span.loc, li.location span, div.location")
            location = location_el.get_text(strip=True) if location_el else ""

            snippet_el = card.select_one("div.job-desc, span.job-desc, div.jobDescription")
            snippet = snippet_el.get_text(strip=True) if snippet_el else ""

            date_el = card.select_one("span.date, span.yet_date, span.age")
            posted = date_el.get_text(strip=True) if date_el else ""

            if title and url:
                jobs.append({
                    "title": title,
                    "company": company,
                    "location": location,
                    "url": url,
                    "source": "Naukri",
                    "posted": posted,
                    "description": snippet,
                })
        except Exception:
            continue

    return jobs


def fetch_jobs(max_queries: int = 8) -> list[dict[str, Any]]:
    """Run Naukri searches and return normalized job listings."""
    session = requests.Session()
    all_jobs: list[dict[str, Any]] = []

    queries = NAUKRI_QUERIES[:max_queries]

    for i, params in enumerate(queries):
        try:
            # Try API first
            resp = session.get(
                NAUKRI_SEARCH_URL,
                params={
                    "noOfResults": "20",
                    "urlType": "search_by_key_loc",
                    "searchType": "adv",
                    "keyword": params["keyword"],
                    "location": params["location"],
                    "seoKey": params["keyword"].replace(" ", "-"),
                    "srcNaukri": "true",
                },
                headers=_get_headers(),
                timeout=30,
            )

            jobs_found = 0

            if resp.status_code == 200:
                try:
                    data = resp.json()
                    job_list = data.get("jobDetails", [])
                    for job_data in job_list:
                        job = _parse_naukri_job(job_data)
                        if job:
                            all_jobs.append(job)
                            jobs_found += 1
                except (ValueError, KeyError):
                    pass

            # If API failed, try HTML scraping
            if jobs_found == 0:
                html_resp = session.get(
                    f"https://www.naukri.com/{params['keyword'].replace(' ', '-')}-jobs-in-{params['location'].replace(' ', '-')}",
                    headers={
                        "User-Agent": random.choice(USER_AGENTS),
                        "Accept": "text/html",
                    },
                    timeout=30,
                )
                if html_resp.status_code == 200:
                    html_jobs = _parse_naukri_html(html_resp.text)
                    all_jobs.extend(html_jobs)
                    jobs_found = len(html_jobs)

            logger.info("Naukri query %d/%d '%s in %s': %d results",
                       i + 1, len(queries), params["keyword"], params["location"], jobs_found)

            # Rate limit: 4-8 second delay
            time.sleep(random.uniform(4, 8))

        except requests.RequestException as e:
            logger.error("Naukri search failed for query %d: %s", i, e)
            continue

    return all_jobs
