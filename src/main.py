"""Daily SAM/ITAM Job Alert — main entry point."""

import logging
import sys
from datetime import datetime, timedelta, timezone

from src.config import DATA_DIR
from src.email_sender import send_email
from src.filters import filter_jobs
from src.history import filter_new_jobs, get_history_stats, mark_as_sent

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger("main")

IST = timezone(timedelta(hours=5, minutes=30))

# ── Source definitions ──────────────────────────────────────────────────────────
# Each source is (name, import_path, fetch_function_name)
# Lazy-imported to avoid import errors if a source's dependency is missing.


def _import_source(module_path: str, func_name: str):
    """Lazy import a source module and return its fetch function."""
    try:
        import importlib
        mod = importlib.import_module(module_path)
        return getattr(mod, func_name)
    except Exception as e:
        logger.warning("Could not import %s: %s", module_path, e)
        return None


SOURCES = [
    # Tier 1: Proper REST APIs (most reliable from any IP)
    ("JSearch (Google for Jobs)", "src.sources.jsearch", "fetch_jobs"),
    ("Jooble", "src.sources.jooble", "fetch_jobs"),
    ("Adzuna", "src.sources.adzuna", "fetch_jobs"),
    ("Himalayas", "src.sources.himalayas", "fetch_jobs"),
    ("RemoteOK", "src.sources.remoteok", "fetch_jobs"),
    # Tier 2: Scraping-based (may fail from datacenter IPs)
    ("LinkedIn", "src.sources.linkedin", "fetch_jobs"),
    ("Google+DDG", "src.sources.google_search", "fetch_jobs"),
    ("Indeed (via Google)", "src.sources.indeed", "fetch_jobs"),
    ("Naukri", "src.sources.naukri", "fetch_jobs"),
    # Tier 3: jobspy (Indeed + Naukri direct)
    ("jobspy (Indeed+Naukri)", "src.sources.jobspy_source", "fetch_jobs"),
]


def deduplicate(jobs: list[dict]) -> list[dict]:
    """Remove exact duplicates by title+company+location."""
    seen = set()
    unique = []
    for job in jobs:
        key = (
            job.get("title", "").lower().strip(),
            job.get("company", "").lower().strip(),
            job.get("location", "").lower().strip(),
        )
        if key not in seen:
            seen.add(key)
            unique.append(job)
    return unique


def generate_match_reason(job: dict) -> str:
    """Generate a short reason why this job matches the profile."""
    title = job.get("title", "").lower()
    reasons = []

    if any(kw in title for kw in ["software asset", "sam", "it asset", "itam"]):
        reasons.append("Core SAM/ITAM role")
    if any(kw in title for kw in ["license", "compliance", "audit"]):
        reasons.append("License compliance focus")
    if any(kw in title for kw in ["flexera", "servicenow"]):
        reasons.append("Matches Flexera/ServiceNow tooling experience")
    if any(kw in title for kw in ["manager", "lead", "senior", "head"]):
        reasons.append("Senior-level role")
    if any(kw in title for kw in ["consultant"]):
        reasons.append("Functional consulting role")
    if any(kw in title for kw in ["optimization", "renewal", "harvesting"]):
        reasons.append("License lifecycle management")

    if not reasons:
        reasons.append("SAM/ITAM relevant role")

    return "; ".join(reasons[:3])


def main():
    logger.info("=" * 60)
    logger.info("SAM/ITAM Job Alert — Starting run")
    logger.info("Run time: %s", datetime.now(IST).strftime("%A, %d %B %Y %I:%M %p IST"))
    logger.info("=" * 60)

    # Ensure data directory exists
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    # ── Fetch jobs from all sources ──────────────────────────────────────────
    all_raw: list[dict] = []
    source_counts: dict[str, int] = {}

    for source_name, module_path, func_name in SOURCES:
        logger.info("Fetching from %s...", source_name)
        fetch_fn = _import_source(module_path, func_name)
        if fetch_fn is None:
            logger.warning("  %s: source not available, skipping", source_name)
            source_counts[source_name] = 0
            continue

        try:
            jobs = fetch_fn()
            all_raw.extend(jobs)
            source_counts[source_name] = len(jobs)
            logger.info("  %s: %d jobs fetched", source_name, len(jobs))
        except Exception as e:
            logger.error("  %s: fetch failed: %s", source_name, e)
            source_counts[source_name] = 0

    logger.info("Total raw jobs from all sources: %d", len(all_raw))

    # ── Deduplicate ──────────────────────────────────────────────────────────
    all_unique = deduplicate(all_raw)
    logger.info("After deduplication: %d unique jobs (removed %d duplicates)",
               len(all_unique), len(all_raw) - len(all_unique))

    # ── Filter and classify ──────────────────────────────────────────────────
    classified = filter_jobs(all_unique)

    verified_active = classified["verified_active"]
    status_uncertain = classified["status_uncertain"]
    excluded_expired = classified["excluded_expired"]
    excluded_developer = classified["excluded_developer"]

    logger.info("After filtering:")
    logger.info("  Verified active: %d", len(verified_active))
    logger.info("  Status uncertain: %d", len(status_uncertain))
    logger.info("  Excluded (expired/stale): %d", len(excluded_expired))
    logger.info("  Excluded (developer/technical): %d", len(excluded_developer))

    # ── Remove already-sent jobs ────────────────────────────────────────────
    new_active = filter_new_jobs(verified_active)
    new_uncertain = filter_new_jobs(status_uncertain)
    logger.info("After history check: %d new active, %d new uncertain", len(new_active), len(new_uncertain))

    # ── Add match reasons ───────────────────────────────────────────────────
    for job in new_active + new_uncertain:
        job["match_reason"] = generate_match_reason(job)

    # ── Send email ──────────────────────────────────────────────────────────
    success = send_email(
        verified_active=new_active,
        status_uncertain=new_uncertain,
        excluded_expired=excluded_expired,
        excluded_developer=excluded_developer,
    )

    if success:
        # ── Mark as sent ────────────────────────────────────────────────────
        mark_as_sent(new_active + new_uncertain)
        logger.info("Email sent and jobs recorded in history")
    else:
        logger.error("Email sending failed — jobs NOT marked as sent")

    # ── Summary ─────────────────────────────────────────────────────────────
    stats = get_history_stats()
    logger.info("History stats: %d total sent previously", stats["total_sent"])
    logger.info("Source breakdown: %s", source_counts)
    logger.info("=" * 60)
    logger.info("Run complete")
    logger.info("=" * 60)

    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
