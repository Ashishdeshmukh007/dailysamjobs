"""Configuration constants for the SAM/ITAM Job Alert system."""

import os
from pathlib import Path

# ── Paths ──────────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
SENT_JOBS_FILE = DATA_DIR / "sent_jobs.json"

# ── Email ──────────────────────────────────────────────────────────────────────
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_USER = os.environ.get("SMTP_USER", "")
SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")
TO_EMAIL = os.environ.get("TO_EMAIL", "deshmukhashish022@gmail.com")
EMAIL_SUBJECT = "Daily SAM / ITAM Job Digest"

# ── JSearch API ────────────────────────────────────────────────────────────────
JSEARCH_API_KEY = os.environ.get("JSEARCH_API_KEY", "")
JSEARCH_BASE_URL = "https://jsearch.p.rapidapi.com"

# ── Jooble API ─────────────────────────────────────────────────────────────────
JOOBLE_API_KEY = os.environ.get("JOOBLE_API_KEY", "")

# ── Adzuna API ─────────────────────────────────────────────────────────────────
ADZUNA_APP_ID = os.environ.get("ADZUNA_APP_ID", "")
ADZUNA_APP_KEY = os.environ.get("ADZUNA_APP_KEY", "")

# ── LinkedIn Guest API ─────────────────────────────────────────────────────────
LINKEDIN_SEARCH_URL = "https://www.linkedin.com/jobs/search/"
LINKEDIN_GUEST_API = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"

# ── Search Queries ─────────────────────────────────────────────────────────────
# Each query is (keywords, location). The script runs all of them.
SEARCH_QUERIES = [
    # Pune-specific
    ("Software Asset Manager", "Pune, Maharashtra, India"),
    ("IT Asset Manager", "Pune, Maharashtra, India"),
    ("SAM Manager", "Pune, Maharashtra, India"),
    ("License Compliance Manager", "Pune, Maharashtra, India"),
    ("Flexera Analyst", "Pune, Maharashtra, India"),
    # India remote / hybrid
    ("Software Asset Manager", "India"),
    ("IT Asset Manager", "India"),
    ("SAM Lead Senior Analyst", "India"),
    ("License Optimization Consultant", "India"),
    ("Audit Defense Consultant", "India"),
    # Global remote
    ("Software Asset Manager Remote", ""),
    ("IT Asset Manager Remote", ""),
]

# JSearch-specific queries (supports OR, more flexible)
JSEARCH_QUERIES = [
    # Pune-focused
    "Software Asset Manager Pune",
    "IT Asset Manager Pune",
    "SAM Manager Pune",
    "License Compliance Manager Pune",
    "Flexera Analyst Pune",
    "ITAM Manager Pune",
    "Software License Manager Pune",
    # India-wide
    "Software Asset Manager India",
    "IT Asset Manager India",
    "SAM Lead India",
    "License Optimization Consultant India",
    "Audit Defense Consultant India",
    "Software Asset Governance Manager India",
    # Remote / Global
    "Software Asset Manager Remote",
    "IT Asset Manager Remote",
    "SAM Manager Remote India",
    "License Compliance Remote",
    # Broader title variations
    "Software Publisher Licensing Specialist",
    "Flexera Consultant license",
    "ServiceNow SAM Pro operations",
    "ITAM Process Manager",
    "Software Compliance Manager",
]

# ── Location Filters ───────────────────────────────────────────────────────────
INCLUDE_LOCATIONS = [
    "pune",
    "pimpri",
    "chinchwad",
    "pune district",
    "maharashtra",
    "india",
    "remote",
    "anywhere",
    "worldwide",
    "global",
    "work from home",
    "hybrid",  # will be further checked for Pune mention
]

# ── Title Exclusion Keywords (hard block) ──────────────────────────────────────
# Jobs with these words in the title are immediately discarded.
TITLE_EXCLUSION_KEYWORDS = [
    # Developer roles
    "developer",
    "servicenow developer",
    "servicenow sam developer",
    "servicenow itam developer",
    "servicenow ham developer",
    "workflow developer",
    "javascript developer",
    "glidescript",
    # Implementation / technical
    "implementation consultant",
    "sam pro implementation",
    "ham implementation",
    "itam implementation",
    "technical consultant",
    "technical architect",
    "solution architect",
    "platform engineer",
    "platform architect",
    # Configuration / integration
    "configuration specialist",
    "integration specialist",
    "integration engineer",
    "api integration",
    "custom app development",
    "cmdb implementation",
    # DevOps / infrastructure
    "devops",
    "devops engineer",
    "site reliability",
    "sre",
    "infrastructure engineer",
    "cloud engineer",
    "systems engineer",
    # Support / entry
    "desktop support",
    "helpdesk",
    "help desk",
    "field support",
    "it support",
    "it helpdesk",
    # Generic technical
    "software engineer",
    "software developer",
    "full stack",
    "fullstack",
    "backend developer",
    "frontend developer",
    "mobile developer",
    "data engineer",
    "data developer",
    "ml engineer",
    "machine learning",
    "ai engineer",
    "cyber security engineer",
    "network engineer",
    "database administrator",
    "dba",
    # Admin roles (not SAM/ITAM governance)
    "system administrator",
    "linux administrator",
    "windows administrator",
    "active directory",
    "azure administrator",
    "aws administrator",
]

# ── Description Exclusion Keywords ─────────────────────────────────────────────
# If these appear heavily in the job description alongside developer keywords,
# the job is likely technical/implementation.
DESCRIPTION_EXCLUSION_KEYWORDS = [
    "glidescript",
    "javascript",
    "rest api integration",
    "custom application development",
    "cmdb implementation",
    "servicenow studio",
    "flow designer",
    "integration hub",
    "middleware configuration",
    "etl pipeline",
    "ci/cd pipeline",
    "terraform",
    "kubernetes",
    "docker",
    "ansible",
    "python scripting",
    "powershell scripting",
    "sql database",
    "stored procedures",
    "unit testing",
    "agile sprint",
    "scrum master",
    "jira administration",
]

# ── SAM/ITAM Relevance Keywords (for scoring) ─────────────────────────────────
SAM_KEYWORDS = [
    "software asset management",
    "it asset management",
    "sam",
    "itam",
    "license management",
    "license compliance",
    "license optimization",
    "license renewal",
    "license harvesting",
    "license reclamation",
    "entitlement governance",
    "software inventory",
    "compliance reporting",
    "audit defense",
    "effective license position",
    "elp",
    "true-up",
    "true up",
    "remediation planning",
    "vendor management",
    "contract management",
    "procurement",
    "flexera",
    "flexnet manager",
    "flexera one",
    "servicenow sam",
    "sam pro",
    "iso 19770",
    "itil",
    "power bi",
    "management dashboard",
    "publisher compliance",
    "software publisher",
    "microsoft licensing",
    "oracle licensing",
    "vmware licensing",
    "adobe licensing",
    "ibm licensing",
    "sap licensing",
]

# ── Seniority Keywords ────────────────────────────────────────────────────────
SENIORITY_KEYWORDS = [
    "senior",
    "lead",
    "manager",
    "head",
    "director",
    "principal",
    "staff",
]

# ── Company Ecosystem (SAM/ITAM tooling partners) ─────────────────────────────
SAM_ECOSYSTEM_COMPANIES = [
    "flexera",
    "servicenow",
    "bmc",
    "cherwell",
    "manageengine",
    "snow software",
    "eracent",
    "certero",
    "license manager",
    "asm group",
    "it asset management group",
    "softcat",
    "bytes technology",
    "cdw",
    "insight",
    "computacenter",
]

# ── User Agent Pool (rotate for LinkedIn) ──────────────────────────────────────
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:128.0) Gecko/20100101 Firefox/128.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
]

# ── History ────────────────────────────────────────────────────────────────────
HISTORY_RETENTION_DAYS = 30
