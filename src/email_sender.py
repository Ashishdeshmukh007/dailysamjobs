"""Gmail SMTP email sender — sends the daily digest as HTML."""

import logging
import smtplib
from datetime import datetime, timezone, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Any

from src.config import (
    EMAIL_SUBJECT,
    SMTP_PASSWORD,
    SMTP_PORT,
    SMTP_SERVER,
    SMTP_USER,
    TO_EMAIL,
)

logger = logging.getLogger(__name__)

IST = timezone(timedelta(hours=5, minutes=30))


def _build_match_reason(job: dict[str, Any]) -> str:
    """Generate a short explanation of why this job matches the profile."""
    title = job.get("title", "").lower()
    desc = job.get("description", "").lower()
    reasons = []

    if any(kw in title for kw in ["software asset", "sam", "it asset", "itam"]):
        reasons.append("Core SAM/ITAM role aligned with your expertise")
    if any(kw in title for kw in ["license", "compliance", "audit"]):
        reasons.append("License compliance and audit defense focus")
    if any(kw in title for kw in ["flexera", "servicenow"]):
        reasons.append("Matches your Flexera/ServiceNow SAM tooling experience")
    if any(kw in title for kw in ["manager", "lead", "senior", "head"]):
        reasons.append("Senior-level position suitable for 9+ years experience")
    if any(kw in title for kw in ["consultant"]):
        reasons.append("Functional/governance-focused consulting role")
    if any(kw in title for kw in ["optimization", "renewal", "harvesting"]):
        reasons.append("License optimization and lifecycle management focus")

    if not reasons:
        reasons.append("SAM/ITAM relevant role matching your profile")

    return "; ".join(reasons[:3])


def _build_service_now_note(job: dict[str, Any]) -> str:
    """Add a note for ServiceNow/Flexera roles clarifying non-technical nature."""
    title = job.get("title", "").lower()
    desc = job.get("description", "").lower()

    if "servicenow" in title or "servicenow" in desc:
        if not any(kw in title for kw in ["developer", "implementation", "technical", "configuration"]):
            return '<p style="color:#6b7280;font-size:12px;margin:4px 0 0 0;"><em>Note: This ServiceNow role focuses on SAM/ITAM operations, governance, and compliance — not development or implementation.</em></p>'
    if "flexera" in title or "flexera" in desc:
        if not any(kw in title for kw in ["developer", "implementation", "technical", "configuration"]):
            return '<p style="color:#6b7280;font-size:12px;margin:4px 0 0 0;"><em>Note: This Flexera role focuses on license management and compliance — not technical configuration.</em></p>'
    return ""


def _build_job_row(job: dict[str, Any], rank: int) -> str:
    """Build an HTML row for a single job listing."""
    title = job.get("title", "Unknown Title")
    company = job.get("company", "Unknown Company")
    location = job.get("location", "Not specified")
    source = job.get("source", "Unknown")
    posted = job.get("posted", "Active")
    url = job.get("url", "#")
    reason = _build_match_reason(job)
    note = _build_service_now_note(job)
    score = job.get("relevance_score", 0)

    return f"""
    <tr>
      <td style="padding:16px 20px;border-bottom:1px solid #e5e7eb;">
        <div style="display:flex;justify-content:space-between;align-items:flex-start;">
          <div style="flex:1;">
            <h3 style="margin:0 0 4px 0;font-size:16px;color:#111827;">
              <a href="{url}" style="color:#1d4ed8;text-decoration:none;">{title}</a>
            </h3>
            <p style="margin:0 0 4px 0;font-size:14px;color:#374151;">{company}</p>
            <p style="margin:0 0 4px 0;font-size:13px;color:#6b7280;">
              📍 {location} &nbsp;|&nbsp; 📌 {source} &nbsp;|&nbsp; 🕐 {posted}
            </p>
            <p style="margin:4px 0 0 0;font-size:13px;color:#059669;">
              ✅ {reason}
            </p>
            {note}
          </div>
          <div style="margin-left:12px;text-align:right;">
            <span style="background:#dbeafe;color:#1e40af;padding:2px 8px;border-radius:12px;font-size:11px;font-weight:600;">{score}/100</span>
            <br>
            <a href="{url}" style="display:inline-block;margin-top:8px;background:#2563eb;color:#fff;padding:6px 14px;border-radius:6px;text-decoration:none;font-size:13px;font-weight:500;">Apply →</a>
          </div>
        </div>
      </td>
    </tr>"""


def _build_email_html(
    verified_active: list[dict[str, Any]],
    status_uncertain: list[dict[str, Any]],
    excluded_expired: list[dict[str, Any]],
    excluded_developer: list[dict[str, Any]],
    run_time: str,
) -> str:
    """Build the complete HTML email body."""
    total_active = len(verified_active)
    total_uncertain = len(status_uncertain)
    total_expired = len(excluded_expired)
    total_dev = len(excluded_developer)

    # Build job rows
    job_rows = ""
    for i, job in enumerate(verified_active[:20], 1):  # Cap at 20
        job_rows += _build_job_row(job, i)

    # Uncertain jobs section
    uncertain_rows = ""
    for i, job in enumerate(status_uncertain[:5], 1):
        uncertain_rows += _build_job_row(job, i)

    # Summary section
    uncertain_section = ""
    if status_uncertain:
        uncertain_section = f"""
        <tr>
          <td style="padding:12px 20px;background:#fffbeb;border-bottom:1px solid #fbbf24;">
            <strong style="color:#92400e;">⚠️ Status uncertain ({total_uncertain}):</strong>
            <span style="color:#92400e;font-size:13px;"> These jobs could not be verified as recently posted but may still be active.</span>
          </td>
        </tr>
        {uncertain_rows}"""

    no_results_section = ""
    if not verified_active and not status_uncertain:
        no_results_section = f"""
        <tr>
          <td style="padding:30px 20px;text-align:center;">
            <p style="font-size:16px;color:#6b7280;margin:0;">No verified active SAM/ITAM matches found today.</p>
            <p style="font-size:13px;color:#9ca3af;margin:8px 0 0 0;">
              Sources checked: JSearch (Google for Jobs), LinkedIn Guest API
            </p>
            <p style="font-size:13px;color:#9ca3af;margin:4px 0 0 0;">
              Excluded: {total_expired} expired/stale · {total_dev} developer/technical
            </p>
          </td>
        </tr>"""

    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"></head>
<body style="margin:0;padding:0;background:#f3f4f6;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0" style="background:#f3f4f6;padding:20px 0;">
    <tr>
      <td align="center">
        <table width="640" cellpadding="0" cellspacing="0" style="background:#ffffff;border-radius:8px;overflow:hidden;box-shadow:0 1px 3px rgba(0,0,0,0.1);">
          <!-- Header -->
          <tr>
            <td style="background:#1e3a5f;padding:24px 20px;text-align:center;">
              <h1 style="margin:0;color:#ffffff;font-size:20px;">📋 Daily SAM / ITAM Job Digest</h1>
              <p style="margin:8px 0 0 0;color:#93c5fd;font-size:13px;">{run_time}</p>
            </td>
          </tr>
          <!-- Summary -->
          <tr>
            <td style="padding:16px 20px;background:#f0fdf4;border-bottom:1px solid #bbf7d0;">
              <table width="100%" cellpadding="0" cellspacing="0">
                <tr>
                  <td width="25%" style="text-align:center;padding:4px;">
                    <div style="font-size:24px;font-weight:700;color:#16a34a;">{total_active}</div>
                    <div style="font-size:11px;color:#6b7280;">Verified Active</div>
                  </td>
                  <td width="25%" style="text-align:center;padding:4px;">
                    <div style="font-size:24px;font-weight:700;color:#d97706;">{total_uncertain}</div>
                    <div style="font-size:11px;color:#6b7280;">Uncertain</div>
                  </td>
                  <td width="25%" style="text-align:center;padding:4px;">
                    <div style="font-size:24px;font-weight:700;color:#dc2626;">{total_expired}</div>
                    <div style="font-size:11px;color:#6b7280;">Expired/Closed</div>
                  </td>
                  <td width="25%" style="text-align:center;padding:4px;">
                    <div style="font-size:24px;font-weight:700;color:#7c3aed;">{total_dev}</div>
                    <div style="font-size:11px;color:#6b7280;">Developer/Tech</div>
                  </td>
                </tr>
              </table>
            </td>
          </tr>
          <!-- Job Listings -->
          {no_results_section}
          {job_rows}
          {uncertain_section}
          <!-- Footer -->
          <tr>
            <td style="padding:16px 20px;background:#f9fafb;border-top:1px solid #e5e7eb;text-align:center;">
              <p style="margin:0;font-size:12px;color:#9ca3af;">
                Sources: JSearch · Jooble · Adzuna · Himalayas · RemoteOK · LinkedIn · Google · Indeed · Naukri<br>
                Jobs ranked by SAM/ITAM relevance, seniority fit, and recency.
              </p>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""


def send_email(
    verified_active: list[dict[str, Any]],
    status_uncertain: list[dict[str, Any]],
    excluded_expired: list[dict[str, Any]],
    excluded_developer: list[dict[str, Any]],
) -> bool:
    """Build and send the daily digest email. Returns True on success."""
    if not SMTP_USER or not SMTP_PASSWORD:
        logger.error("SMTP credentials not set — cannot send email")
        return False

    run_time = datetime.now(IST).strftime("%A, %d %B %Y at %I:%M %p IST")

    html_body = _build_email_html(
        verified_active,
        status_uncertain,
        excluded_expired,
        excluded_developer,
        run_time,
    )

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"{EMAIL_SUBJECT} — {datetime.now(IST).strftime('%d %b %Y')}"
    msg["From"] = f"SAM/ITAM Job Bot <{SMTP_USER}>"
    msg["To"] = TO_EMAIL
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    try:
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(SMTP_USER, [TO_EMAIL], msg.as_string())
        logger.info("Email sent successfully to %s", TO_EMAIL)
        return True
    except smtplib.SMTPAuthenticationError:
        logger.error("SMTP authentication failed — check SMTP_USER and SMTP_PASSWORD")
        return False
    except Exception as e:
        logger.error("Failed to send email: %s", e)
        return False
