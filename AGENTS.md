# AGENTS.md

## What this is

Daily SAM/ITAM job alert automation. Python script runs via GitHub Actions at 9:00 AM IST, scrapes jobs from 10 sources (JSearch, Jooble, Adzuna, Himalayas, RemoteOK, LinkedIn, Google, Indeed, Naukri, jobspy), filters, sends HTML email via Gmail SMTP.

## Run locally

```bash
cd "/Users/ashishdeshmukh/projects/Open Code Projects/Job Alert"
pip3 install -r requirements.txt
python3 -m src.main
```

Script requires env vars: `JSEARCH_API_KEY`, `SMTP_USER`, `SMTP_PASSWORD`, `TO_EMAIL`. Without them it runs but fetches 0 results and skips email.

## Architecture

- `src/main.py` — entry point. Orchestrates: fetch → dedup → filter → history check → email → mark sent.
- `src/sources/jsearch.py` — JSearch API client (RapidAPI, Google for Jobs aggregator).
- `src/sources/jooble.py` — Jooble API client (70+ countries aggregator).
- `src/sources/adzuna.py` — Adzuna API client (12+ countries).
- `src/sources/himalayas.py` — Himalayas API client (remote jobs, no auth needed).
- `src/sources/remoteok.py` — RemoteOK API client (remote jobs, no auth needed).
- `src/sources/linkedin.py` — LinkedIn guest API scraper. No login needed. Uses `/jobs-guest/` endpoint with random User-Agent rotation.
- `src/sources/google_search.py` — Google search scraper. Surfaces jobs from Naukri, Indeed, Glassdoor, company pages via Google queries like `site:naukri.com "software asset manager" Pune`.
- `src/sources/indeed.py` — Indeed India scraper. Direct searches on in.indeed.com with location and keyword params.
- `src/sources/naukri.py` — Naukri.com scraper. Tries Naukri API first, falls back to HTML scraping.
- `src/sources/jobspy_source.py` — jobspy library (Indeed + Naukri direct scraping).
- `src/filters.py` — 58 title exclusion keywords, description scanning, location filtering, relevance scoring (0-100).
- `src/history.py` — reads/writes `data/sent_jobs.json`. Prunes entries older than 30 days.
- `src/email_sender.py` — Gmail SMTP with HTML template.
- `src/config.py` — all constants: search queries, exclusion lists, scoring weights.

## Key conventions

- **No API keys in code.** All secrets via env vars / GitHub Secrets.
- **No developer/implementation roles.** 58 title keywords + 25 description keywords filter these out.
- **Dedup by title+company+location.** History file prevents re-sending.
- **LinkedIn scraping is low-volume.** Guest API works without proxies at our query count (~12 queries, 2 pages max each). Rate limited with 3-7s random delays.
- **Google Search rate limits aggressively.** 5-10s delays between queries. If blocked, script continues with other sources.
- **Naukri may block datacenter IPs.** Tries API first, falls back to HTML. GitHub Actions IPs sometimes get blocked — JSearch covers Naukri via Google for Jobs as backup.
- **Indeed sometimes 403s.** Script retries with alternate URL format. Indeed also covered via JSearch.
- **GitHub Actions cron is UTC.** Workflow uses `timezone: "Asia/Kolkata"` to run at 9:00 AM IST.
- **History commits back to repo.** After each run, `data/sent_jobs.json` is committed via `github-actions[bot]`.

## Testing

Manual trigger via GitHub Actions `workflow_dispatch`. Set `test_mode: true` to run without sending email.

Local dry run: `python3 -m src.main` — will fetch LinkedIn jobs but skip email if SMTP vars not set.

## Setup

See `SETUP.md` for JSearch API key, Gmail App Password, and GitHub repo setup instructions.

## Working Guidelines (Karpathy Principles)

These guidelines reduce common LLM coding mistakes. Bias toward caution over speed. For trivial tasks, use judgment.

### 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them — don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

### 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

### 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it — don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

### 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

**These guidelines are working if:** fewer unnecessary changes in diffs, fewer rewrites due to overcomplication, and clarifying questions come before implementation rather than after mistakes.
