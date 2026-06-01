"""Job history tracking — prevents sending the same job twice."""

import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from src.config import HISTORY_RETENTION_DAYS, SENT_JOBS_FILE

logger = logging.getLogger(__name__)


def _load_history() -> list[dict[str, Any]]:
    """Load the sent jobs history file."""
    if not SENT_JOBS_FILE.exists():
        return []
    try:
        with open(SENT_JOBS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        logger.warning("Could not read history file — starting fresh")
        return []


def _save_history(history: list[dict[str, Any]]) -> None:
    """Save the sent jobs history file."""
    SENT_JOBS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(SENT_JOBS_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2, ensure_ascii=False)


def _job_key(job: dict[str, Any]) -> str:
    """Generate a unique key for a job based on title + company + location."""
    title = job.get("title", "").lower().strip()
    company = job.get("company", "").lower().strip()
    location = job.get("location", "").lower().strip()
    return f"{title}|{company}|{location}"


def filter_new_jobs(jobs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Remove jobs that have already been sent. Returns only new jobs."""
    history = _load_history()
    sent_keys = {entry.get("key") for entry in history}
    sent_urls = {entry.get("url") for entry in history if entry.get("url")}

    new_jobs = []
    for job in jobs:
        key = _job_key(job)
        url = job.get("url", "")

        if key in sent_keys:
            logger.debug("Skipping duplicate: %s", job.get("title"))
            continue
        if url and url in sent_urls:
            logger.debug("Skipping duplicate URL: %s", url)
            continue

        new_jobs.append(job)

    return new_jobs


def mark_as_sent(jobs: list[dict[str, Any]]) -> None:
    """Add jobs to the history file after sending."""
    history = _load_history()
    now = datetime.now(timezone.utc).isoformat()

    for job in jobs:
        history.append({
            "key": _job_key(job),
            "url": job.get("url", ""),
            "title": job.get("title", ""),
            "company": job.get("company", ""),
            "sent_date": now,
        })

    # Prune old entries
    cutoff = datetime.now(timezone.utc) - timedelta(days=HISTORY_RETENTION_DAYS)
    history = [
        entry for entry in history
        if datetime.fromisoformat(entry.get("sent_date", now)) > cutoff
    ]

    _save_history(history)
    logger.info("History updated — %d entries total", len(history))


def get_history_stats() -> dict[str, int]:
    """Return summary stats about the history."""
    history = _load_history()
    return {
        "total_sent": len(history),
        "oldest": min((e.get("sent_date", "") for e in history), default="none"),
        "newest": max((e.get("sent_date", "") for e in history), default="none"),
    }
