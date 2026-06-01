# Setup Guide — Daily SAM/ITAM Job Alert

## Overview

This automation sends you a daily email at **9:00 AM IST** with current, active SAM/ITAM job listings from **15+ job platforms**. It runs in the cloud via GitHub Actions — no laptop needed.

### Sources Covered

| Source | Auth Required | Coverage |
|--------|--------------|----------|
| JSearch | Free API key | LinkedIn, Indeed, Glassdoor, ZipRecruiter, Monster, CareerBuilder, SimplyHired |
| Jooble | Free API key | 70+ countries aggregator |
| Adzuna | Free API key | 12+ countries |
| Himalayas | None | Remote jobs worldwide |
| RemoteOK | None | Remote jobs worldwide |
| LinkedIn | None | Global (guest scraping) |
| Google/DDG | None | Best effort |
| Indeed | None | Best effort |
| Naukri | None | Best effort |
| jobspy | None | Indeed + Naukri direct |

---

## Step 1: Get API Keys (All Free)

### 1a. JSearch API Key (RapidAPI)

JSearch aggregates jobs from LinkedIn, Indeed, Glassdoor, ZipRecruiter, and more via Google for Jobs.

1. Go to **https://rapidapi.com** and sign up (free)
2. Go to **https://rapidapi.com/letscrape-6bRBa3QxxO5/api/jsearch**
3. Click **"Subscribe to Test"** (free tier)
4. Choose the **Basic** plan ($0/month)
5. Go to the **Endpoints** tab
6. Copy your **X-Rapidapi-Key** value

### 1b. Jooble API Key

Jooble aggregates jobs from 70+ countries.

1. Go to **https://jooble.org/api/about**
2. Fill in the registration form (name, email, website/reason)
3. Click **Register**
4. Copy the API key from the confirmation page/email

### 1c. Adzuna API Keys

Adzuna covers 12+ countries with job listings.

1. Go to **https://developer.adzuna.com**
2. Click **Register** and create a free account
3. After email verification, go to **My Apps**
4. Click **Create New App**
   - App name: `Job Alert Bot`
   - Description: `Daily job digest automation`
5. Copy both:
   - **App ID** (e.g., `12345`)
   - **App Key** (e.g., `abcdef1234567890abcdef`)

---

## Step 2: Get a Gmail App Password

Since you have 2FA enabled, you need an App Password (not your regular Gmail password).

1. Go to **https://myaccount.google.com/security**
2. Under "How you sign in to Google", click **2-Step Verification**
   - You may need to sign in again
3. Scroll down and click **App passwords**
   - If you don't see this option, make sure 2FA is fully enabled
4. In the app password dialog:
   - **App name:** Type `Job Alert Bot`
   - Click **Create**
5. Google will show a **16-character password** like: `abcd efgh ijkl mnop`
6. **Copy this password immediately** — it won't be shown again

---

## Step 3: Create a GitHub Repository

### 3a. Check your GitHub plan

1. Go to **https://github.com/settings/billing**
2. Under "Plans and usage", check your plan:
   - **Free plan**: Public repos are free. Private repos get 2,000 Actions minutes/month.
   - **Either works fine** — this automation uses ~2-5 minutes per run.

### 3b. Create the repository

1. Go to **https://github.com/new**
2. **Repository name:** `job-alert` (or any name you prefer)
3. **Visibility:**
   - **Public** (Recommended) — Simpler, no billing concerns, Actions are always free
   - **Private** — Also works, uses your free Actions minutes
4. **DO NOT** initialize with README, .gitignore, or license (we'll push our own files)
5. Click **Create repository**

### 3c. Push the code to GitHub

Open Terminal and run these commands:

```bash
cd "/Users/ashishdeshmukh/projects/Open Code Projects/Job Alert"

# Initialize git
git init
git add .
git commit -m "Initial commit: SAM/ITAM job alert automation"

# Connect to your GitHub repo (replace YOUR_USERNAME and YOUR_REPO_NAME)
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git
git branch -M main
git push -u origin main
```

---

## Step 4: Add GitHub Secrets

GitHub Secrets store your API keys and passwords securely. They're never visible in the code or logs.

1. Go to your repo on GitHub
2. Click **Settings** (tab at the top)
3. In the left sidebar, expand **Secrets and variables** → click **Actions**
4. Click **New repository secret** for each of these:

| Name | Value | Where to get it |
|------|-------|-----------------|
| `SMTP_USER` | `deshmukhashish022@gmail.com` | Your Gmail address |
| `SMTP_PASSWORD` | `abcdefghijklmnop` | The 16-char App Password from Step 2 |
| `TO_EMAIL` | `deshmukhashish022@gmail.com` | Where to receive the digest |
| `JSEARCH_API_KEY` | `your-rapidapi-key` | The X-Rapidapi-Key from Step 1a |
| `JOOBLE_API_KEY` | `your-jooble-api-key` | The API key from Step 1b |
| `ADZUNA_APP_ID` | `12345` | The App ID from Step 1c |
| `ADZUNA_APP_KEY` | `abcdef123456` | The App Key from Step 1c |

For each secret:
1. Click **New repository secret**
2. Enter the **Name** exactly as shown above (case-sensitive)
3. Enter the **Value**
4. Click **Add secret**

---

## Step 5: Enable GitHub Actions

1. Go to your repo on GitHub
2. Click the **Actions** tab
3. If prompted, click **"I understand my workflows, go ahead and enable them"**
4. You should see "Daily SAM/ITAM Job Alert" listed

---

## Step 6: Test the Automation

### Option A: Manual trigger (recommended first test)

1. Go to **Actions** → **Daily SAM/ITAM Job Alert**
2. Click **Run workflow** (right side)
3. Optionally check **Test mode** to run without sending email
4. Click **Run workflow**
5. Wait 2-3 minutes, then check:
   - The workflow run should show ✅ green
   - Check your email for the digest

### Option B: Check the logs

1. Click on the workflow run
2. Expand each step to see output
3. Look for source counts like:
   - "Himalayas: 20 jobs fetched"
   - "RemoteOK: 15 jobs fetched"
   - "JSearch: 25 jobs fetched"
   - "Email sent successfully"

---

## Step 7: Verify Email Delivery

After the first successful run:
1. Check your inbox at `deshmukhashish022@gmail.com`
2. The email subject will be: **"Daily SAM / ITAM Job Digest — DD Mon YYYY"**
3. If you don't see it:
   - Check **Spam/Junk** folder
   - Search for "SAM/ITAM Job Digest" in Gmail
   - Add `deshmukhashish022@gmail.com` to your contacts

---

## Troubleshooting

### "SMTP authentication failed"
- Your App Password may be incorrect. Generate a new one at https://myaccount.google.com/security → App passwords
- Make sure you copied all 16 characters (no spaces)

### "JSearch: 0 jobs fetched"
- Check the GitHub secret `JSEARCH_API_KEY` is set correctly
- You may need to wait a few minutes after subscribing to the RapidAPI free tier

### "Jooble: 0 jobs fetched"
- Check the GitHub secret `JOOBLE_API_KEY` is set correctly

### "Adzuna: 0 jobs fetched"
- Check both `ADZUNA_APP_ID` and `ADZUNA_APP_KEY` secrets are set correctly

### "LinkedIn: 0 jobs fetched"
- This is normal occasionally — LinkedIn's guest API can be flaky
- The script still works using other sources

### Workflow doesn't run on schedule
- GitHub Actions cron is best-effort. Delays of 5-15 minutes are normal
- Make sure the Actions tab is enabled in your repo settings

### How to stop the automation
- Go to **Actions** → **Daily SAM/ITAM Job Alert** → **Disable workflow**

---

## File Structure

```
job-alert/
├── .github/workflows/daily-jobs.yml   # GitHub Actions scheduler
├── src/
│   ├── main.py                         # Entry point (orchestrates all sources)
│   ├── config.py                       # Configuration constants
│   ├── filters.py                      # Job filtering and scoring
│   ├── history.py                      # Tracks sent jobs
│   ├── email_sender.py                 # Gmail SMTP sender
│   └── sources/
│       ├── jsearch.py                  # JSearch API (Google for Jobs)
│       ├── jooble.py                   # Jooble API (70+ countries)
│       ├── adzuna.py                   # Adzuna API (12+ countries)
│       ├── himalayas.py                # Himalayas API (remote jobs)
│       ├── remoteok.py                 # RemoteOK API (remote jobs)
│       ├── linkedin.py                 # LinkedIn guest scraper
│       ├── google_search.py            # Google + DuckDuckGo
│       ├── indeed.py                   # Indeed (via Google)
│       ├── naukri.py                   # Naukri scraper
│       └── jobspy_source.py            # jobspy (Indeed + Naukri direct)
├── data/
│   └── sent_jobs.json                  # Persistent history
├── requirements.txt                    # Python dependencies
└── SETUP.md                            # This file
```

---

## Customization

### Add/remove search queries
Edit `src/config.py` → `JSEARCH_QUERIES`, `SEARCH_QUERIES`, and query lists in each source file.

### Change excluded titles
Edit `src/config.py` → `TITLE_EXCLUSION_KEYWORDS` list.

### Change email recipient
Update the `TO_EMAIL` GitHub secret.

### Change schedule
Edit `.github/workflows/daily-jobs.yml` → `cron` expression. Use https://crontab.guru/ for help.
