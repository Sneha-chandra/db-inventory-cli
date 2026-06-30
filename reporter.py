"""Output formatting for db-inventory-cli."""

import json
import csv
import io
from typing import dict as Dict


def bytes_to_human(size_bytes: int) -> str:
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} PB"


def format_text(data: dict) -> str:
    lines = []
    lines.append("=" * 70)
    lines.append(f"  DB INVENTORY REPORT — {data['database']} ({data['db_type']})")
    lines.append("=" * 70)
    lines.append(f"  Host version : {data['version']}")
    lines.append(f"  Scanned at   : {data['scanned_at']}")
    lines.append(f"  Stale if not updated in {data['stale_threshold_days']} days")
    lines.append("")

    tables = data["tables"]
    total_tables = len(tables)
    stale_tables = [t for t in tables if t["is_stale"]]
    active_tables = [t for t in tables if not t["is_stale"]]
    total_rows = sum(t["row_count"] for t in tables)
    total_size = sum(t["data_size_bytes"] for t in tables)

    lines.append(f"  SUMMARY: {total_tables} tables | {len(stale_tables)} stale | {len(active_tables)} active")
    lines.append(f"           {total_rows:,} total rows | {bytes_to_human(total_size)} total data size")
    lines.append("")

    if stale_tables:
        lines.append("  ⚠️  STALE TABLES (candidates for decommission)")
        lines.append("  " + "-" * 68)
        lines.append(f"  {'TABLE':<35} {'ROWS':>10} {'SIZE':>10} {'LAST UPDATED':<20}")
        lines.append("  " + "-" * 68)
        for t in stale_tables:
            lines.append(
                f"  {t['table_name']:<35} {t['row_count']:>10,} {bytes_to_human(t['data_size_bytes']):>10}  "
                f"{t['last_updated'] or 'Never':>20}"
            )
        lines.append("")

    lines.append("  ✅  ACTIVE TABLES")
    lines.append("  " + "-" * 68)
    lines.append(f"  {'TABLE':<35} {'ROWS':>10} {'SIZE':>10} {'LAST UPDATED':<20}")
    lines.append("  " + "-" * 68)
    for t in active_tables:
        lines.append(
            f"  {t['table_name']:<35} {t['row_count']:>10,} {bytes_to_human(t['data_size_bytes']):>10}  "
            f"{t['last_updated'] or 'N/A':>20}"
        )

    lines.append("")
    lines.append("=" * 70)
    return "\n".join(lines)


def format_json(data: dict) -> str:
    return json.dumps(data, indent=2)


def format_csv(data: dict) -> str:
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=[
        "table_name", "row_count", "data_size_bytes", "index_size_bytes",
        "last_updated", "is_stale", "comment"
    ])
    writer.writeheader()
    for table in data["tables"]:
        writer.writerow(table)
    return output.getvalue()


def format_report(data: dict, output_format: str = "text") -> str:
    if output_format == "json":
        return format_json(data)
    elif output_format == "csv":
        return format_csv(data)
    else:
        return format_text(data)
