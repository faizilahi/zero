# Faiz Elahi Remote Job Hunter

Production-grade **job discovery + ranking + notification + tracking** system for remote United States Data Engineering, Analytics Engineering, AI Data Engineering, and Data Platform roles.

It does **not** auto-apply. Automated applications can be added later as an optional module.

Candidate: **Faiz Elahi** · 11 years · J-2 EAD (no sponsorship needed) · Princeton, NJ · Remote US only.

---

## What it does

Twice a day (default **8:00 AM** and **6:00 PM America/New_York**, configurable in `config.yaml`) the system:

1. Searches public ATS APIs (Greenhouse, Lever, Ashby, SmartRecruiters) plus remote job boards (Remotive, RemoteOK, Jobicy).
2. Keeps only roles that look genuinely **US remote**.
3. Deduplicates across sources, preferring employer apply links.
4. Scores each job against the resume/profile (0–100).
5. Stores history in SQLite.
6. Writes Markdown, CSV, JSON, and HTML reports.
7. Notifies via email / Telegram / Slack / Discord when configured.
8. Can fire urgent alerts for exceptional matches (fit ≥ 93 plus recency, pay, Cortex, staff/lead Snowflake, etc.).

If a provider fails, the run continues and the report says it failed. Compensation that is not disclosed is stored as **Not disclosed**. Unclear remote roles are flagged, not claimed as remote.

---

## Windows 11 (primary)

### 1. Install Python 3.12+

Install from https://www.python.org/downloads/windows/  
During setup, check **Add python.exe to PATH**.

Confirm:

```powershell
python --version
```

### 2. Get the project

```powershell
cd path\to\zero\job_hunter
```

### 3. Create and activate a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks scripts:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### 4. Install dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 5. Configure `.env`

```powershell
copy .env.example .env
notepad .env
```

Fill in only the channels you use (SMTP, Telegram, Slack, Discord). Never commit `.env`.

### 6. Resume

A sanitized resume (no phone/email/address) is already at:

`data/resume/faiz_elahi_resume.md`

To use your own PDF or DOCX, drop it in `data/resume/` and set `candidate.resume_path` in `config.yaml`. The parser strips email/phone/street patterns and **does not send the resume to third-party websites**.

### 7. Initialize the database

```powershell
python -m app.main init
python -m app.main parse-resume
```

### 8. First manual search

```powershell
python -m app.main search --dry-run
python -m app.main search
```

`--dry-run` fetches and ranks real jobs but does not persist or notify. Production reports never contain dummy jobs.

Limit to one source:

```powershell
python -m app.main search --source greenhouse
```

### 9. Dashboard

```powershell
python -m app.main dashboard
```

Then open the URL Streamlit prints (usually http://localhost:8501). You can filter jobs and mark **Interested / Applied / Skip**.

### 10. Scheduler (long-running)

```powershell
python -m app.main scheduler
```

This process stays running and searches at the times in `config.yaml`.

### 11. Windows Task Scheduler (optional)

Run as Administrator:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\windows\install-task-scheduler.ps1
```

This registers a daily logon task that starts the APScheduler service. Alternatively register two `python -m app.main search` tasks at 8:00 AM and 6:00 PM Eastern.

Manual one-shot search script:

```powershell
.\scripts\windows\run-search.ps1
```

---

## Linux / macOS

```bash
cd job_hunter
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m app.main init
python -m app.main parse-resume
python -m app.main search --dry-run
python -m app.main scheduler
```

Setup helper: `scripts/unix/setup.sh`

---

## Configuration (no code edits)

| File | Purpose |
| --- | --- |
| `config.yaml` | Schedule, thresholds, remote-only, provider toggles |
| `config/skills.yaml` | Weighted skills and aliases |
| `config/job_titles.yaml` | Target titles and categories |
| `config/companies.yaml` | ATS board tokens (Greenhouse / Lever / Ashby / SmartRecruiters) |
| `config/queries.yaml` | Search query variants |
| `config/negative_filters.yaml` | Roles to drop (frontend, help desk, etc.) |
| `.env` | Secrets only |

Change times here:

```yaml
schedule:
  timezone: America/New_York
  morning: "08:00"
  evening: "18:00"
```

---

## CLI

```bash
python -m app.main search
python -m app.main search --dry-run
python -m app.main search --source greenhouse
python -m app.main report
python -m app.main notify
python -m app.main scheduler
python -m app.main dashboard
python -m app.main init
python -m app.main parse-resume
```

---

## Docker

```powershell
cd job_hunter
docker compose up --build
```

The compose file runs the scheduler. Mount `./data` and `./reports` so SQLite and reports survive restarts.

---

## Cheap VPS / cloud

1. Use a $5–12/mo Ubuntu VPS (or a Windows VPS if you prefer).
2. Install Python 3.12, clone the repo, create the venv, copy `.env`.
3. Run under systemd, for example:

```
ExecStart=/home/ubuntu/zero/job_hunter/.venv/bin/python -m app.main scheduler
WorkingDirectory=/home/ubuntu/zero/job_hunter
Restart=always
```

4. Point SMTP at Gmail/Outlook/SES. For Gmail use an app password, not your main password.
5. Optional: put Streamlit behind SSH tunnel or a reverse proxy; do not expose it to the public internet without auth.

---

## Scoring (0–100)

| Signal | Weight |
| --- | --- |
| Technical skill overlap | 30 |
| Role / function alignment | 20 |
| Seniority | 10 |
| Remote confidence | 15 |
| Resume similarity | 10 |
| Compensation attractiveness | 5 |
| Industry / domain | 3 |
| Recency | 5 |
| Work authorization compatibility | 2 |

Keyword matching is always on. Optional OpenAI / Anthropic / Gemini / Ollama adapters exist but the system works with **no LLM key**. The resume is not uploaded to those APIs unless you later enable enrichment.

Remote confidence default threshold: **70**. Fit score default notification threshold: **72**. Urgent: **93** plus a trigger (fresh posting, ≥ $180k, Cortex, staff/lead Snowflake, strong C2C, etc.).

---

## Data

- SQLite default: `data/jobs.db`
- Reports: `reports/YYYY-MM-DD_morning.md` (plus `.csv` / `.json` / `.html`)
- Profile: `data/candidate_profile.json` (no contact PII)

Job statuses: `NEW`, `REVIEW`, `INTERESTED`, `APPLIED`, `INTERVIEW`, `REJECTED`, `OFFER`, `SKIPPED`, `EXPIRED`.

You are not re-notified about a seen job unless salary changes, the description changes materially, it is reposted after a meaningful gap, or status changes.

---

## Tests

```powershell
cd job_hunter
pytest
```

Tests use fixtures clearly marked **TEST DATA**. They never present dummy jobs as real production results.

---

## Legal / politeness

Providers use documented public JSON endpoints and official remote-board APIs. The crawler does **not** bypass CAPTCHAs, logins, or anti-bot systems. Invalid ATS tokens are skipped. Requests include a descriptive User-Agent and retries/backoff.

---

## Architecture (Phase 1)

```
job_hunter/app
  candidate/     resume parse + profile
  providers/     greenhouse, lever, ashby, smartrecruiters, remotive, remoteok, jobicy
  processing/    remote filter, salary, skills, dedupe, dates, titles
  scoring/       weighted fit score
  storage/       SQLite
  reporting/     md / csv / json / html
  notifications/ email, telegram, slack, discord, desktop
  scheduler/     APScheduler
  dashboard/     Streamlit
```

**Phase 2** (hooks already present): more Workday boards, company auto-discovery growth, optional LLM match explanations, richer dashboard charts.

**Phase 3** (not implemented): assisted applications, resume-version recommendations.
