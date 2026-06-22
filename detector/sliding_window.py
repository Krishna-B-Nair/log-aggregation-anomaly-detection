import sqlite3
import logging
from typing import Optional
from db.repository import (
    insert_anomaly,
    get_latest_timestamp,
    get_error_count_in_window,
    get_5xx_count_in_window,
    get_ip_flood_counts_in_window
)

logger = logging.getLogger(__name__)

class SlidingWindowDetector:
    """
    Evaluates incoming log entries against threshold rules using time-based sliding windows.
    Hardcoded rule configurations for Day 8, prior to Day 9's dynamic Rule Engine implementation.
    """

    def __init__(self, conn: sqlite3.Connection, run_id: Optional[int] = None):
        self.conn = conn
        self.run_id = run_id

    def run_all_checks(self, reference_time: Optional[str] = None) -> None:
        """
        Runs all anomaly checks against the specified reference time.
        Defaults to the latest log timestamp if no reference_time is provided.
        """
        if not reference_time:
            reference_time = get_latest_timestamp(self.conn)
            if not reference_time:
                logger.info("No logs in database. Skipping anomaly detection.")
                return
        
        # 1-minute windows
        self.check_error_spike(reference_time, window_mins=1, threshold=10, severity="HIGH")
        self.check_ip_flood(reference_time, window_mins=1, threshold=50, severity="MEDIUM")
        
        # 5-minute windows
        self.check_5xx_spike(reference_time, window_mins=5, threshold=20, severity="CRITICAL")

    def check_error_spike(self, ref_time: str, window_mins: int, threshold: int, severity: str) -> None:
        """Flags an anomaly if ERROR/CRITICAL logs exceed the threshold in the given window."""
        count = get_error_count_in_window(self.conn, ref_time, window_mins)
        if count > threshold:
            desc = f"ERROR_SPIKE: {count} errors in the last {window_mins} min(s) (Threshold: {threshold})."
            logger.warning(desc)
            insert_anomaly(self.conn, rule_id=None, run_id=self.run_id, severity=severity, description=desc)

    def check_5xx_spike(self, ref_time: str, window_mins: int, threshold: int, severity: str) -> None:
        """Flags an anomaly if 5xx endpoint errors exceed the threshold in the given window."""
        count = get_5xx_count_in_window(self.conn, ref_time, window_mins)
        if count > threshold:
            desc = f"ENDPOINT_5XX_SPIKE: {count} 5xx errors in the last {window_mins} min(s) (Threshold: {threshold})."
            logger.warning(desc)
            insert_anomaly(self.conn, rule_id=None, run_id=self.run_id, severity=severity, description=desc)

    def check_ip_flood(self, ref_time: str, window_mins: int, threshold: int, severity: str) -> None:
        """Flags an anomaly if requests from a single IP exceed the threshold in the given window."""
        ip_counts = get_ip_flood_counts_in_window(self.conn, ref_time, window_mins)
        for ip, count in ip_counts.items():
            if count > threshold:
                desc = f"IP_FLOOD: {count} requests from {ip} in the last {window_mins} min(s) (Threshold: {threshold})."
                logger.warning(desc)
                insert_anomaly(self.conn, rule_id=None, run_id=self.run_id, severity=severity, description=desc)