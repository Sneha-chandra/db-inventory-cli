#!/usr/bin/env python3
"""
DB Inventory CLI — Scan a MySQL or PostgreSQL database and report table stats,
row counts, data sizes, and flag stale tables for decommissioning.

Usage:
  python main.py --type mysql --host localhost --db mydb --user root --password secret
  python main.py --type postgres --host localhost --db mydb --user postgres --format csv
"""

import argparse
import sys
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from scanner import scan_database
from reporter import format_report


def main():
    parser = argparse.ArgumentParser(
        description="DB Inventory CLI — Scan databases and flag stale tables",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Scan a MySQL database
  python main.py --type mysql --host localhost --db mydb --user root --password secret

  # Scan PostgreSQL, output as JSON, save to file
  python main.py --type postgres --host localhost --db mydb --user postgres --format json --output report.json

  # Flag tables not updated in 30 days as stale (default: 90)
  python main.py --type mysql --host localhost --db mydb --user root --stale-days 30

  # Use environment variables instead of flags
  export DB_HOST=localhost DB_USER=root DB_PASSWORD=secret DB_NAME=mydb DB_TYPE=mysql
  python main.py
        """
    )
    parser.add_argument("--type", dest="db_type", choices=["mysql", "postgres"],
                        default=os.getenv("DB_TYPE", "mysql"), help="Database type")
    parser.add_argument("--host", default=os.getenv("DB_HOST", "localhost"), help="Database host")
    parser.add_argument("--port", type=int, default=None, help="Database port (default: 3306 for MySQL, 5432 for Postgres)")
    parser.add_argument("--user", default=os.getenv("DB_USER", ""), help="Database user")
    parser.add_argument("--password", default=os.getenv("DB_PASSWORD", ""), help="Database password")
    parser.add_argument("--db", dest="database", default=os.getenv("DB_NAME", ""), help="Database name")
    parser.add_argument("--stale-days", type=int, default=90, help="Days without update to flag as stale (default: 90)")
    parser.add_argument("--format", choices=["text", "json", "csv"], default="text", help="Output format")
    parser.add_argument("--output", help="Save report to file")

    args = parser.parse_args()

    if not args.database:
        print("Error: --db (database name) is required", file=sys.stderr)
        sys.exit(1)

    port = args.port or (3306 if args.db_type == "mysql" else 5432)

    print(f"Scanning {args.db_type.upper()} database '{args.database}' at {args.host}:{port}...", file=sys.stderr)

    try:
        data = scan_database(
            db_type=args.db_type,
            host=args.host,
            port=port,
            user=args.user,
            password=args.password,
            database=args.database,
            stale_days=args.stale_days
        )
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    report = format_report(data, output_format=args.format)

    if args.output:
        Path(args.output).write_text(report, encoding="utf-8")
        print(f"Report saved to: {args.output}", file=sys.stderr)
    else:
        print(report)


if __name__ == "__main__":
    main()
