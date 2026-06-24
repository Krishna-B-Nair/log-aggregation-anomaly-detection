import logging
import sqlite3
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, Optional

from db.repository import (
    get_alert_rules,
    get_last_anomaly_time,
    get_error_count_in_window,
    get_5xx_count_in_window,
    get_ip_flood_counts_in_window,
    insert_anomaly
)

logger = logging.getLogger(__name__)

class RuleEngine:
    """
    Evaluates configurable alert rules against recent log entries, 
    triggering anomalies while respecting cooldown periods.
    """

    def __init__(self, conn: sqlite3.Connection) -> None:
        """
        Args:
            conn: An active SQLite database connection.
        """
        self.conn = conn

    def evaluate_rules(self, reference_time_str: Optional[str] = None) -> None:
        """
        Loads all rules from the DB and evaluates them against recent logs.
        
        Args:
            reference_time_str: Formatted time string ('YYYY-MM-DD HH:MM:SS'). Defaults to now.
        """
        if not reference_time_str:
            reference_time_str = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')

        try:
            ref_dt = datetime.fromisoformat(reference_time_str.replace('Z', '+00:00'))
            if ref_dt.tzinfo is None:
                ref_dt = ref_dt.replace(tzinfo=timezone.utc)
        except ValueError:
            ref_dt = datetime.strptime(reference_time_str, '%Y-%m-%d %H:%M:%S').replace(tzinfo=timezone.utc)

        rules = get_alert_rules(self.conn)
        for rule in rules:
            try:
                self._evaluate_single_rule(rule, reference_time_str, ref_dt)
            except Exception as e:
                logger.error("Error evaluating rule '%s': %s", rule.get('name', 'Unknown'), e)

    def _evaluate_single_rule(self, rule: Dict[str, Any], ref_time_str: str, ref_dt: datetime) -> None:
        rule_id = rule.get("id")
        rule_name = rule.get("name")
        rule_type = rule.get("rule_type")
        threshold = rule.get("threshold", 0)
        window_minutes = rule.get("window_minutes", 1)
        cooldown_minutes = rule.get("cooldown_minutes", 5)
        severity = rule.get("severity", "MEDIUM")

        if not rule_id or not rule_type:
            logger.warning("Invalid rule definition missing ID or Type. Skipping.")
            return

        # --- Cooldown Evaluation ---
        last_time_str = get_last_anomaly_time(self.conn, rule_id)
        if last_time_str:
            try:
                last_dt = datetime.fromisoformat(last_time_str.replace('Z', '+00:00'))
                if last_dt.tzinfo is None:
                    last_dt = last_dt.replace(tzinfo=timezone.utc)

                if ref_dt - last_dt < timedelta(minutes=cooldown_minutes):
                    logger.debug("Rule '%s' is in cooldown. Skipping.", rule_name)
                    return
            except ValueError as e:
                logger.warning("Failed parsing previous anomaly timestamp for rule '%s': %s", rule_name, e)

        # --- Rule Evaluation ---
        triggered = False
        description = ""

        if rule_type == "error_spike":
            count = get_error_count_in_window(self.conn, ref_time_str, window_minutes)
            if count > threshold:
                triggered = True
                description = f"Error Spike: {count} errors > {threshold} within {window_minutes}m."

        elif rule_type == "5xx_spike":
            count = get_5xx_count_in_window(self.conn, ref_time_str, window_minutes)
            if count > threshold:
                triggered = True
                description = f"5xx Spike: {count} events > {threshold} within {window_minutes}m."

        elif rule_type == "ip_flood":
            ip_counts = get_ip_flood_counts_in_window(self.conn, ref_time_str, window_minutes)
            for ip, count in ip_counts.items():
                if count > threshold:
                    triggered = True
                    description = f"IP Flood: {ip} generated {count} requests > {threshold} within {window_minutes}m."
                    break  # Fire once per rule interval, ignoring secondary IPs until cooldown passes

        # --- Trigger Action ---
        if triggered:
            self._trigger_anomaly(rule_id, severity, description)

    def _trigger_anomaly(self, rule_id: int, severity: str, description: str) -> None:
        insert_anomaly(self.conn, rule_id, None, severity, description)
        self.conn.commit()
        logger.warning("ANOMALY FIRED: [%s] Rule %s - %s", severity, rule_id, description)