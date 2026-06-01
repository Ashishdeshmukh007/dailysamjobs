"""jobspy source — direct scraping of Indeed + Naukri via python-jobspy library."""

import logging
from typing import Any

logger = logging.getLogger(__name__)

# jobspy is optional — install with: pip install python-jobspy
try:
    from jobspy import scrape_jobs as jobspy_scrape
    JOBSPY_AVAILABLE = True
except ImportError:
    JOBSPY_AVAILABLE = False
    logger.warning("jobspy not installed — run: pip install python-jobspy")


# jobspy search queries
JOBSPY_QUERIES = [
    {"search_term": "software asset manager", "location": "Pune, India"},
    {"search_term": "IT asset manager", "location": "Pune, India"},
    {"search_term": "SAM manager", "location": "India"},
    {"search_term": "license compliance", "location": "India"},
    {"search_term": "software asset manager", "location": "Remote"},
    {"search_term": "Flexera", "location": "India"},
]


def _parse_jobspy_row(row: Any) -> dict[str, Any] | None:
    """Convert a jobspy DataFrame row to our normalized schema."""
    try:
        title = str(row.get("title", "")).strip()
        company = str(row.get("company", "")).strip()
        url = str(row.get("url", "")) or str(row.get("job_url", ""))
        location = str(row.get("location", "")) or ""
        description = str(row.get("description", ""))[:500]
        posted = str(row.get("date_posted", "")) or ""
        site = str(row.get("site", "")) or ""

        if not title or not url or url == "nan":
            return None

        # Map site names to friendly labels
        source_map = {
            "indeed": "Indeed",
            "linkedin": "LinkedIn",
            "naukri": "Naukri",
            "glassdoor": "Glassdoor",
        }
        source = source_map.get(str(site).lower(), f"jobspy ({site})")

        return {
            "title": title,
            "company": company,
            "location": location,
            "url": url,
            "source": source,
            "posted": posted,
            "description": description,
        }
    except Exception as e:
        logger.debug("Failed to parse jobspy row: %s", e)
        return None


def fetch_jobs() -> list[dict[str, Any]]:
    """Fetch jobs via jobspy (Indeed + Naukri direct scraping)."""
    if not JOBSPY_AVAILABLE:
        logger.warning("jobspy not available — skipping")
        return []

    all_jobs: list[dict[str, Any]] = []

    for params in JOBSPY_QUERIES:
        try:
            results = jobspy_scrape(
                site_name=["indeed", "naukri"],
                search_term=params["search_term"],
                location=params["location"],
                results_wanted=25,
                hours_old=168,  # 7 days
            )

            # jobspy returns a pandas DataFrame
            if results is not None and hasattr(results, "iterrows"):
                for _, row in results.iterrows():
                    job = _parse_jobspy_row(row)
                    if job:
                        all_jobs.append(job)

            logger.info("jobspy query '%s in %s': results fetched",
                       params["search_term"], params["location"])

        except Exception as e:
            logger.error("jobspy query '%s' failed: %s", params["search_term"], e)
            continue

    return all_jobs
