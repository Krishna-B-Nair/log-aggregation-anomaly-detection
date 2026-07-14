import sqlite3
import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

def insert_entry(conn: sqlite3.Connection, run_id: int, entry: Dict[str, Any]) -> int:
    """
    Inserts a single parsed log entry into the database.
    
    Args:
        conn: SQLite connection object.
        run_id: ID of the active ingestion run.
        entry: Dictionary containing log fields.
        
    Returns:
        The ID of the newly inserted log entry.
    """
    query = """
        INSERT INTO log_entries 
        (run_id, source_ip, timestamp, level, method, path, status_code, message, raw_log, format_type)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """
    cursor = conn.cursor()
    try:
        cursor.execute(query, (
            run_id,
            entry.get('source_ip'),
            entry.get('timestamp'),
            entry.get('level'),
            entry.get('method'),
            entry.get('path'),
            entry.get('status_code'),
            entry.get('message'),
            entry.get('raw_log'),
            entry.get('format_type')
        ))
        return cursor.lastrowid
    except sqlite3.Error as e:
        logger.error("Failed to insert log entry: %s", e)
        raise

def get_entries(conn: sqlite3.Connection, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
    """
    Retrieves a paginated list of log entries.
    """
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM log_entries ORDER BY timestamp DESC LIMIT ? OFFSET ?", 
        (limit, offset)
    )
    return [dict(row) for row in cursor.fetchall()]

def get_by_severity(conn: sqlite3.Connection, level: str, limit: int = 100) -> List[Dict[str, Any]]:
    """
    Retrieves log entries filtered by their severity/level.
    """
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM log_entries WHERE level = ? ORDER BY timestamp DESC LIMIT ?", 
        (level.upper(), limit)
    )
    return [dict(row) for row in cursor.fetchall()]

def get_by_timerange(conn: sqlite3.Connection, start_time: str, end_time: str, limit: int = 100) -> List[Dict[str, Any]]:
    """
    Retrieves log entries within a specific ISO 8601 time range.
    """
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM log_entries WHERE timestamp BETWEEN ? AND ? ORDER BY timestamp DESC LIMIT ?",
        (start_time, end_time, limit)
    )
    return [dict(row) for row in cursor.fetchall()]

# --- NEW METHODS FOR DAY 8 ---

def insert_anomaly(conn: sqlite3.Connection, rule_id: Optional[int], run_id: Optional[int], severity: str, description: str) -> int:
    """Inserts a detected anomaly into the anomalies table."""
    query = """
        INSERT INTO anomalies (rule_id, run_id, severity, description)
        VALUES (?, ?, ?, ?)
    """
    cursor = conn.cursor()
    cursor.execute(query, (rule_id, run_id, severity, description))
    return cursor.lastrowid

def get_latest_timestamp(conn: sqlite3.Connection) -> Optional[str]:
    """Fetches the timestamp of the most recent log entry."""
    cursor = conn.cursor()
    cursor.execute("SELECT MAX(timestamp) FROM log_entries")
    row = cursor.fetchone()
    return row[0] if row else None

def get_error_count_in_window(conn: sqlite3.Connection, reference_time: str, window_mins: int) -> int:
    """Counts ERROR and CRITICAL logs within the given window."""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT COUNT(*) FROM log_entries 
        WHERE level IN ('ERROR', 'CRITICAL') 
        AND timestamp BETWEEN datetime(?, ?) AND ?
    """, (reference_time, f'-{window_mins} minutes', reference_time))
    return cursor.fetchone()[0]

def get_5xx_count_in_window(conn: sqlite3.Connection, reference_time: str, window_mins: int) -> int:
    """Counts 5xx status codes within the given window."""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT COUNT(*) FROM log_entries 
        WHERE status_code >= 500 AND status_code < 600
        AND timestamp BETWEEN datetime(?, ?) AND ?
    """, (reference_time, f'-{window_mins} minutes', reference_time))
    return cursor.fetchone()[0]

def get_ip_flood_counts_in_window(conn: sqlite3.Connection, reference_time: str, window_mins: int) -> Dict[str, int]:
    """Gets a frequency map of source IPs within the given window."""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT source_ip, COUNT(*) FROM log_entries 
        WHERE source_ip IS NOT NULL
        AND timestamp BETWEEN datetime(?, ?) AND ?
        GROUP BY source_ip
    """, (reference_time, f'-{window_mins} minutes', reference_time))
    return {row[0]: row[1] for row in cursor.fetchall()}

def get_anomalies(conn: sqlite3.Connection, limit: int = 100) -> List[Dict[str, Any]]:
    """Retrieves detected anomalies for verification."""
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM anomalies ORDER BY detected_at DESC LIMIT ?", (limit,))
    return [dict(row) for row in cursor.fetchall()]
def get_alert_rules(conn: sqlite3.Connection) -> List[Dict[str, Any]]:
    """
    Retrieves all configured alert rules from the database.
    """
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM alert_rules")
    return [dict(row) for row in cursor.fetchall()]

def get_last_anomaly_time(conn: sqlite3.Connection, rule_id: int) -> Optional[str]:
    """
    Gets the detected_at timestamp of the most recent anomaly triggered by a specific rule.
    Useful for checking cooldown periods.
    """
    cursor = conn.cursor()
    # Assuming Day 1 schema defaults trigger timestamps to 'detected_at'
    # Using MAX(detected_at) gets the latest chronological string assuming ISO8601 or SQLite format
    cursor.execute("""
        SELECT MAX(detected_at) FROM anomalies 
        WHERE rule_id = ?
    """, (rule_id,))
    row = cursor.fetchone()
    return row[0] if row else None
def get_logs_filtered(
    conn: sqlite3.Connection,
    severity: Optional[str] = None,
    source_ip: Optional[str] = None,
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
    format_type: Optional[str] = None,
    status_code: Optional[int] = None,
    limit: int = 100
) -> List[Dict[str, Any]]:
    """Retrieves log entries matching dynamic optional filters."""
    query = "SELECT * FROM log_entries WHERE 1=1"
    params: List[Any] = []
    
    if severity:
        query += " AND level = ?"
        params.append(severity.upper())
    if source_ip:
        query += " AND source_ip = ?"
        params.append(source_ip)
    if start_time:
        query += " AND timestamp >= ?"
        params.append(start_time)
    if end_time:
        query += " AND timestamp <= ?"
        params.append(end_time)
    if format_type:
        query += " AND format_type = ?"
        params.append(format_type)
    if status_code:
        query += " AND status_code = ?"
        params.append(status_code)

    query += " ORDER BY timestamp DESC LIMIT ?"
    params.append(limit)

    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute(query, params)
    return [dict(row) for row in cursor.fetchall()]

def get_anomalies_filtered(
    conn: sqlite3.Connection,
    severity: Optional[str] = None,
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
    limit: int = 100
) -> List[Dict[str, Any]]:
    """Retrieves anomalies matching dynamic optional filters."""
    query = "SELECT * FROM anomalies WHERE 1=1"
    params: List[Any] = []
    
    if severity:
        query += " AND severity = ?"
        params.append(severity.upper())
    if start_time:
        query += " AND detected_at >= ?"
        params.append(start_time)
    if end_time:
        query += " AND detected_at <= ?"
        params.append(end_time)

    query += " ORDER BY detected_at DESC LIMIT ?"
    params.append(limit)

    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute(query, params)
    return [dict(row) for row in cursor.fetchall()]
# ... (existing imports and functions remain unchanged)

# --- NEW METHODS FOR DAY 11 ---

def get_total_logs_count(conn: sqlite3.Connection) -> int:
    """Gets the absolute total count of log entries."""
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM log_entries")
    return cursor.fetchone()[0]

def get_severity_breakdown(conn: sqlite3.Connection) -> Dict[str, int]:
    """Gets a count of logs grouped by severity level."""
    cursor = conn.cursor()
    cursor.execute("SELECT level, COUNT(*) FROM log_entries GROUP BY level")
    return {row[0]: row[1] for row in cursor.fetchall() if row[0]}

def get_top_error_endpoints(conn: sqlite3.Connection, limit: int = 5) -> List[Dict[str, Any]]:
    """Gets the top endpoints generating 4xx and 5xx errors."""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT path, COUNT(*) as count 
        FROM log_entries 
        WHERE status_code >= 400 AND path IS NOT NULL
        GROUP BY path 
        ORDER BY count DESC LIMIT ?
    """, (limit,))
    return [{"path": row[0], "count": row[1]} for row in cursor.fetchall()]

def get_top_source_ips(conn: sqlite3.Connection, limit: int = 5) -> List[Dict[str, Any]]:
    """Gets the top source IPs by request volume."""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT source_ip, COUNT(*) as count 
        FROM log_entries 
        WHERE source_ip IS NOT NULL
        GROUP BY source_ip 
        ORDER BY count DESC LIMIT ?
    """, (limit,))
    return [{"source_ip": row[0], "count": row[1]} for row in cursor.fetchall()]

def insert_alert_rule(
    conn: sqlite3.Connection,
    name: str,
    description: str,
    condition_type: str,
    threshold: int,
    window_mins: int,
    severity: str,
    cooldown_mins: int = 5
) -> int:
    """Inserts a new alert rule into the database."""
    query = """
        INSERT INTO alert_rules (
            name,
            description,
            condition_type,
            threshold,
            window_mins,
            severity,
            cooldown_mins
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """
    cursor = conn.cursor()
    cursor.execute(query, (
        name,
        description,
        condition_type,
        threshold,
        window_mins,
        severity,
        cooldown_mins
    ))
    return cursor.lastrowid
def delete_alert_rule(conn: sqlite3.Connection, rule_id: int) -> bool:
    """Deletes an alert rule by ID. Returns True if a row was deleted."""
    cursor = conn.cursor()
    cursor.execute("DELETE FROM alert_rules WHERE id = ?", (rule_id,))
    return cursor.rowcount > 0