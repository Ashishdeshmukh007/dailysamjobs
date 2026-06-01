"""Job filtering, exclusion, and relevance scoring."""

import re
from typing import Any

from src.config import (
    DESCRIPTION_EXCLUSION_KEYWORDS,
    INCLUDE_LOCATIONS,
    SAM_ECOSYSTEM_COMPANIES,
    SAM_KEYWORDS,
    SENIORITY_KEYWORDS,
    TITLE_EXCLUSION_KEYWORDS,
)


def _normalize(text: str) -> str:
    """Lowercase and strip extra whitespace."""
    return re.sub(r"\s+", " ", text.lower().strip())


def _title_excluded(title: str) -> bool:
    """Check if a job title matches any exclusion keyword."""
    title_norm = _normalize(title)
    for kw in TITLE_EXCLUSION_KEYWORDS:
        if _normalize(kw) in title_norm:
            return True
    return False


def _description_excluded(description: str) -> bool:
    """Check if the description is heavily weighted toward excluded technical keywords."""
    if not description:
        return False
    desc_norm = _normalize(description)
    matches = sum(1 for kw in DESCRIPTION_EXCLUSION_KEYWORDS if _normalize(kw) in desc_norm)
    # If 3+ exclusion keywords found, likely a technical role
    return matches >= 3


def _location_match(location: str) -> bool:
    """Check if the job location matches our include criteria."""
    loc_norm = _normalize(location)

    # Direct match
    for incl in INCLUDE_LOCATIONS:
        if incl in loc_norm:
            # For "hybrid", require "pune" to also appear
            if incl == "hybrid":
                if "pune" in loc_norm or "pimpri" in loc_norm:
                    return True
                continue
            return True

    return False


def _compute_relevance_score(title: str, company: str, description: str) -> int:
    """Compute a 0-100 relevance score for SAM/ITAM roles."""
    score = 0
    title_norm = _normalize(title)
    company_norm = _normalize(company)
    desc_norm = _normalize(description)

    # SAM/ITAM keyword relevance (up to 30 points)
    sam_hits = sum(1 for kw in SAM_KEYWORDS if _normalize(kw) in title_norm or _normalize(kw) in desc_norm)
    score += min(sam_hits * 10, 30)

    # Ecosystem company match (up to 20 points)
    if any(co in company_norm for co in SAM_ECOSYSTEM_COMPANIES):
        score += 20

    # Seniority fit (up to 15 points)
    if any(s in title_norm for s in SENIORITY_KEYWORDS):
        score += 15

    # Flexera / ServiceNow non-developer context (up to 10 points)
    if "flexera" in title_norm or "servicenow" in title_norm:
        # Check it's NOT a developer role
        if not any(ex in title_norm for ex in ["developer", "implementation", "technical", "configuration"]):
            score += 10

    # License/compliance focus (up to 10 points)
    license_kw = ["license", "compliance", "audit", "renewal", "true-up", "elp"]
    if any(lk in title_norm for lk in license_kw):
        score += 10

    return min(score, 100)


def _classify_posted(posted: str | None) -> str:
    """Classify how recently a job was posted."""
    if not posted:
        return "unknown"
    posted_norm = posted.lower()
    if "hour" in posted_norm or "minute" in posted_norm:
        return "today"
    if "1 day" in posted_norm or "yesterday" in posted_norm:
        return "1 day ago"
    if "day" in posted_norm:
        # Try to extract number
        match = re.search(r"(\d+)\s*day", posted_norm)
        if match:
            days = int(match.group(1))
            if days <= 3:
                return f"{days} days ago"
            if days <= 7:
                return f"{days} days ago"
            return f"{days} days ago (stale)"
    if "week" in posted_norm:
        return "this week"
    return "unknown"


def filter_jobs(jobs: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """
    Filter and classify jobs.

    Returns:
        {
            "verified_active": [...],       # Good matches, verified active
            "status_uncertain": [...],       # Good match but age unknown
            "excluded_expired": [...],       # Excluded due to stale/expired
            "excluded_developer": [...],     # Excluded due to technical/developer
        }
    """
    results: dict[str, list[dict[str, Any]]] = {
        "verified_active": [],
        "status_uncertain": [],
        "excluded_expired": [],
        "excluded_developer": [],
    }

    for job in jobs:
        title = job.get("title", "")
        description = job.get("description", "")
        location = job.get("location", "")

        # Stage 1: Title exclusion
        if _title_excluded(title):
            job["exclusion_reason"] = "developer/technical title"
            results["excluded_developer"].append(job)
            continue

        # Stage 2: Description exclusion
        if _description_excluded(description):
            job["exclusion_reason"] = "technical/implementation focus"
            results["excluded_developer"].append(job)
            continue

        # Stage 3: Location filter
        if not _location_match(location):
            job["exclusion_reason"] = "location not in target areas"
            results["excluded_expired"].append(job)
            continue

        # Stage 4: Relevance scoring
        job["relevance_score"] = _compute_relevance_score(
            title, job.get("company", ""), description
        )

        # Stage 5: Recency classification
        posted_class = _classify_posted(job.get("posted"))
        job["posted_class"] = posted_class

        if posted_class == "stale":
            job["exclusion_reason"] = "posted too long ago"
            results["excluded_expired"].append(job)
            continue

        # Classify by status
        if posted_class in ("today", "1 day ago", "2 days ago", "3 days ago"):
            results["verified_active"].append(job)
        elif posted_class in ("unknown",):
            results["status_uncertain"].append(job)
        else:
            results["verified_active"].append(job)

    # Sort each category by relevance score (descending)
    for key in results:
        results[key].sort(key=lambda j: j.get("relevance_score", 0), reverse=True)

    return results
