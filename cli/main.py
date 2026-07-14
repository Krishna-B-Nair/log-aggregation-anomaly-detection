# cli/main.py
import argparse
import sqlite3
import sys
from pathlib import Path
from typing import Any, Dict, List

from tabulate import tabulate

from db.init import DB_PATH
from db.repository import (
    get_logs_filtered,
    get_anomalies_filtered,
    get_total_logs_count,
    get_severity_breakdown,
    get_top_error_endpoints,
    get_top_source_ips,
    get_alert_rules
)
from parser.orchestrator import process_file


def print_table(data: List[Dict[str, Any]], keys_to_show: List[str] = None) -> None:
    """Helper to print a list of dictionaries as a clean table."""
    if not data:
        print("No results found.")
        return

    if keys_to_show:
        filtered_data = [{k: v for k, v in row.items() if k in keys_to_show} for row in data]
    else:
        filtered_data = data

    print(tabulate(filtered_data, headers="keys", tablefmt="grid"))


def handle_ingest(args: argparse.Namespace) -> None:
    """Handles manual file ingestion."""
    file_path = Path(args.file)
    if not file_path.exists():
        print(f"Error: File '{file_path}' does not exist.", file=sys.stderr)
        sys.exit(1)
        
    print(f"Ingesting {file_path}...")
    process_file(file_path)
    print("Ingestion complete.")


def handle_query(args: argparse.Namespace) -> None:
    """Handles querying log entries."""
    with sqlite3.connect(DB_PATH) as conn:
        logs = get_logs_filtered(
            conn=conn,
            severity=args.severity,
            source_ip=args.source_ip,
            start_time=args.start_time,
            end_time=args.end_time,
            format_type=args.format,
            status_code=args.status_code,
            limit=args.limit
        )
    
    # Displaying a subset of fields to keep the terminal readable
    display_keys = ["id", "timestamp", "level", "source_ip", "method", "path", "status_code"]
    print_table(logs, display_keys)


def handle_anomalies(args: argparse.Namespace) -> None:
    """Handles querying detected anomalies."""
    with sqlite3.connect(DB_PATH) as conn:
        anomalies = get_anomalies_filtered(
            conn=conn,
            severity=args.severity,
            start_time=args.start_time,
            end_time=args.end_time,
            limit=args.limit
        )
    print_table(anomalies, ["id", "detected_at", "severity", "rule_id", "description"])


def handle_stats(args: argparse.Namespace) -> None:
    """Handles displaying aggregate statistics."""
    with sqlite3.connect(DB_PATH) as conn:
        total = get_total_logs_count(conn)
        severity_breakdown = get_severity_breakdown(conn)
        top_endpoints = get_top_error_endpoints(conn)
        top_ips = get_top_source_ips(conn)

    print("=== System Statistics ===\n")
    print(f"Total Logs Parsed: {total}\n")
    
    print("--- Severity Breakdown ---")
    print_table([{"Level": k, "Count": v} for k, v in severity_breakdown.items()])
    print("\n--- Top 5 Error Endpoints ---")
    print_table(top_endpoints)
    print("\n--- Top 5 Source IPs ---")
    print_table(top_ips)


def handle_rules(args: argparse.Namespace) -> None:
    """Handles listing alert rules."""
    with sqlite3.connect(DB_PATH) as conn:
        rules = get_alert_rules(conn)
    print_table(rules, ["id", "name", "condition_type", "threshold", "window_mins", "severity", "cooldown_mins"])


def main() -> None:
    parser = argparse.ArgumentParser(description="Log Aggregation & Anomaly Flagging CLI")
    subparsers = parser.add_subparsers(dest="command", required=True, help="Available commands")

    # Ingest Command
    parser_ingest = subparsers.add_parser("ingest", help="Ingest a log file manually")
    parser_ingest.add_argument("--file", required=True, help="Path to the log file")
    parser_ingest.set_defaults(func=handle_ingest)

    # Query Command
    parser_query = subparsers.add_parser("query", help="Query parsed logs")
    parser_query.add_argument("--severity", help="Filter by severity level (e.g., ERROR, INFO)")
    parser_query.add_argument("--source-ip", help="Filter by source IP")
    parser_query.add_argument("--start-time", help="Start timestamp (ISO 8601)")
    parser_query.add_argument("--end-time", help="End timestamp (ISO 8601)")
    parser_query.add_argument("--format", help="Filter by log format (e.g., apache, nginx, app)")
    parser_query.add_argument("--status-code", type=int, help="Filter by HTTP status code")
    parser_query.add_argument("--limit", type=int, default=100, help="Max results to return (default: 100)")
    parser_query.set_defaults(func=handle_query)

    # Anomalies Command
    parser_anomalies = subparsers.add_parser("anomalies", help="View detected anomalies")
    parser_anomalies.add_argument("--severity", help="Filter by anomaly severity")
    parser_anomalies.add_argument("--start-time", help="Start timestamp (ISO 8601)")
    parser_anomalies.add_argument("--end-time", help="End timestamp (ISO 8601)")
    parser_anomalies.add_argument("--limit", type=int, default=100, help="Max results to return")
    parser_anomalies.set_defaults(func=handle_anomalies)

    # Stats Command
    parser_stats = subparsers.add_parser("stats", help="View summary statistics")
    parser_stats.set_defaults(func=handle_stats)

    # Rules Command
    parser_rules = subparsers.add_parser("rules", help="List configured alert rules")
    parser_rules.set_defaults(func=handle_rules)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()