import sqlite3
import logging

logger = logging.getLogger(__name__)


def start_run(conn: sqlite3.Connection, file_name: str) -> int:
    """
    Creates a new ingestion run record when a log file parsing begins.
    
    Args:
        conn: SQLite connection object.
        file_name: Name of the file being processed.
        
    Returns:
        The ID of the ingestion run.
    """
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO ingestion_runs (file_name) VALUES (?)",
            (file_name,)
        )
        return cursor.lastrowid
    except sqlite3.Error as e:
        logger.error("Failed to start ingestion run for file %s: %s", file_name, e)
        raise

def update_run_stats(conn: sqlite3.Connection, run_id: int, entries_parsed: int, errors: int) -> None:
    """
    Updates the completion statistics for an existing ingestion run.
    """
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE ingestion_runs SET entries_parsed = ?, errors = ? WHERE id = ?",
            (entries_parsed, errors, run_id)
        )
    except sqlite3.Error as e:
        logger.error("Failed to update stats for run_id %d: %s", run_id, e)
        raise