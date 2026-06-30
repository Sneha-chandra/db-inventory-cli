# DB Inventory CLI 🗄️

> A Python CLI that connects to a MySQL or PostgreSQL database, scans all tables, reports row counts, data sizes, and **flags stale tables** (not updated in N days) as decommission candidates.

**Inspired by DB-Hub**, the internal database governance platform I architected at NVIDIA that tracked 122K+ databases org-wide and helped decommission 90K+ stale assets — eliminating infrastructure debt at scale.

---

## Features

- **Multi-database support** — MySQL and PostgreSQL
- **Staleness detection** — flags tables with no updates beyond a configurable threshold
- **Rich stats** — row counts, data size, index size, last updated timestamp
- **Three output formats** — human-readable text, JSON, CSV
- **File export** — save reports for auditing or automation pipelines
- **Env var support** — configure via `.env` file or shell environment

---

## Project Structure

```
db-inventory-cli/
├── main.py           # CLI entry point (argument parsing, orchestration)
├── scanner.py        # Database connection + inspection logic
├── reporter.py       # Output formatting (text / JSON / CSV)
├── requirements.txt  # Python dependencies
├── .env.example      # Environment variable template
└── README.md
```

---

## Setup

### 1. Clone the repo
```bash
git clone https://github.com/sneha-chandra/db-inventory-cli.git
cd db-inventory-cli
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure your database credentials
```bash
cp .env.example .env
# Edit .env with your connection details
```

---

## Usage

```bash
# Scan a MySQL database (text output)
python main.py --type mysql --host localhost --db mydb --user root --password secret

# Scan PostgreSQL, output as JSON
python main.py --type postgres --host localhost --db mydb --user postgres --format json

# Flag tables not updated in 30 days (default: 90)
python main.py --type mysql --host localhost --db mydb --user root --stale-days 30

# Save CSV report to file
python main.py --type mysql --host localhost --db mydb --user root --format csv --output report.csv

# Use environment variables from .env
python main.py
```

---

## Sample Output

```
======================================================================
  DB INVENTORY REPORT — production_db (MySQL)
======================================================================
  Host version : 8.0.32
  Scanned at   : 2026-06-30T14:22:11
  Stale if not updated in 90 days

  SUMMARY: 12 tables | 3 stale | 9 active
           4,821,302 total rows | 2.3 GB total data size

  ⚠️  STALE TABLES (candidates for decommission)
  ----------------------------------------------------------------------
  TABLE                               ROWS        SIZE   LAST UPDATED
  ----------------------------------------------------------------------
  legacy_audit_log                 182,441      512.0 MB  2025-10-12 08:00:01
  temp_migration_backup              2,300       18.5 MB  Never
  old_user_sessions                      0        0.1 MB  Never

  ✅  ACTIVE TABLES
  ----------------------------------------------------------------------
  TABLE                               ROWS        SIZE   LAST UPDATED
  ----------------------------------------------------------------------
  users                            423,891      128.3 MB  2026-06-30 09:14:22
  orders                         1,204,800      890.1 MB  2026-06-30 14:20:11
  ...
======================================================================
```

---

## How It Works

1. **Connect** — establishes a connection to the target database
2. **Scan** — queries `information_schema` (MySQL) or `pg_catalog` (PostgreSQL) to retrieve table metadata
3. **Analyze** — compares each table's `last_updated` timestamp against the staleness threshold
4. **Report** — outputs a formatted report with stale tables highlighted as decommission candidates

---

## Extending It

**Schedule a daily scan and email the report:**
```python
import smtplib
from email.mime.text import MIMEText

report = format_report(data, "text")
msg = MIMEText(report)
msg["Subject"] = f"DB Inventory Report — {data['database']}"
# ... send via smtplib
```

**Pipe JSON output into a monitoring dashboard:**
```bash
python main.py --format json | jq '.tables[] | select(.is_stale == true)'
```

---

## Related Work

- **DB-Hub** (NVIDIA internal) — production-scale governance platform tracking 122K+ databases with Datadog, ServiceNow, and Helios integration
- [MoM Assist Lite](https://github.com/sneha-chandra/mom-assist-lite) — LLM-powered meeting summarizer

---

## Author

**Sneha Chandra** — Technical Program Manager Intern @ NVIDIA  
[LinkedIn](https://linkedin.com/in/sneha-chandra-euphoria) · [GitHub](https://github.com/sneha-chandra)
