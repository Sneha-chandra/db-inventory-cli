"""Database scanning logic — connects and inspects schemas, tables, and staleness."""

import os
from datetime import datetime, timedelta
from typing import Optional


def get_connection(db_type: str, host: str, port: int, user: str, password: str, database: str):
    if db_type == "mysql":
        try:
            import mysql.connector
        except ImportError:
            raise ImportError("Run: pip install mysql-connector-python")
        return mysql.connector.connect(host=host, port=port, user=user, password=password, database=database)
    elif db_type == "postgres":
        try:
            import psycopg2
        except ImportError:
            raise ImportError("Run: pip install psycopg2-binary")
        return psycopg2.connect(host=host, port=port, user=user, password=password, dbname=database)
    else:
        raise ValueError(f"Unsupported db_type: {db_type}. Use 'mysql' or 'postgres'")


def scan_mysql(conn, stale_days: int) -> dict:
    cursor = conn.cursor(dictionary=True)
    stale_cutoff = datetime.now() - timedelta(days=stale_days)

    # Get database metadata
    cursor.execute("SELECT DATABASE() as db_name, VERSION() as version")
    meta = cursor.fetchone()

    # Get all tables with stats
    cursor.execute("""
        SELECT
            TABLE_NAME        AS table_name,
            TABLE_ROWS        AS row_count,
            DATA_LENGTH       AS data_size_bytes,
            INDEX_LENGTH      AS index_size_bytes,
            CREATE_TIME       AS created_at,
            UPDATE_TIME       AS last_updated,
            TABLE_COMMENT     AS comment
        FROM information_schema.TABLES
        WHERE TABLE_SCHEMA = DATABASE()
        ORDER BY TABLE_NAME
    """)
    tables_raw = cursor.fetchall()

    tables = []
    for t in tables_raw:
        last_updated = t["last_updated"]
        is_stale = (
            last_updated is None or
            (isinstance(last_updated, datetime) and last_updated < stale_cutoff)
        )
        tables.append({
            "table_name": t["table_name"],
            "row_count": t["row_count"] or 0,
            "data_size_bytes": t["data_size_bytes"] or 0,
            "index_size_bytes": t["index_size_bytes"] or 0,
            "created_at": str(t["created_at"]) if t["created_at"] else None,
            "last_updated": str(last_updated) if last_updated else None,
            "is_stale": is_stale,
            "comment": t["comment"] or ""
        })

    cursor.close()
    return {
        "database": meta["db_name"],
        "version": meta["version"],
        "db_type": "MySQL",
        "scanned_at": datetime.now().isoformat(),
        "stale_threshold_days": stale_days,
        "tables": tables
    }


def scan_postgres(conn, stale_days: int) -> dict:
    cursor = conn.cursor()
    stale_cutoff = datetime.now() - timedelta(days=stale_days)

    cursor.execute("SELECT current_database(), version()")
    db_name, version = cursor.fetchone()

    cursor.execute("""
        SELECT
            c.relname                          AS table_name,
            c.reltuples::bigint                AS row_count,
            pg_total_relation_size(c.oid)      AS total_size_bytes,
            pg_relation_size(c.oid)            AS data_size_bytes,
            s.last_autoanalyze                 AS last_updated,
            obj_description(c.oid)             AS comment
        FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        LEFT JOIN pg_stat_user_tables s ON s.relname = c.relname
        WHERE c.relkind = 'r' AND n.nspname = 'public'
        ORDER BY c.relname
    """)
    tables_raw = cursor.fetchall()

    tables = []
    for t in tables_raw:
        last_updated = t[4]
        is_stale = last_updated is None or (isinstance(last_updated, datetime) and last_updated < stale_cutoff)
        tables.append({
            "table_name": t[0],
            "row_count": t[1] or 0,
            "data_size_bytes": t[3] or 0,
            "index_size_bytes": (t[2] or 0) - (t[3] or 0),
            "last_updated": str(last_updated) if last_updated else None,
            "is_stale": is_stale,
            "comment": t[5] or ""
        })

    cursor.close()
    return {
        "database": db_name,
        "version": version.split(",")[0],
        "db_type": "PostgreSQL",
        "scanned_at": datetime.now().isoformat(),
        "stale_threshold_days": stale_days,
        "tables": tables
    }


def scan_database(db_type: str, host: str, port: int, user: str,
                  password: str, database: str, stale_days: int = 90) -> dict:
    conn = get_connection(db_type, host, port, user, password, database)
    try:
        if db_type == "mysql":
            return scan_mysql(conn, stale_days)
        else:
            return scan_postgres(conn, stale_days)
    finally:
        conn.close()
