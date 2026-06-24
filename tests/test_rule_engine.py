import sqlite3
import unittest
from datetime import datetime, timezone, timedelta

from detector.rule_engine import RuleEngine
from db.repository import get_anomalies

class TestRuleEngine(unittest.TestCase):
    def setUp(self) -> None:
        """Set up an in-memory database and populate it with required schema."""
        self.conn = sqlite3.connect(':memory:')
        self._init_schema()
        self.engine = RuleEngine(self.conn)
        self.ref_time = datetime.now(timezone.utc)
        self.ref_time_str = self.ref_time.strftime('%Y-%m-%d %H:%M:%S')

    def tearDown(self) -> None:
        self.conn.close()

    def _init_schema(self) -> None:
        cursor = self.conn.cursor()
        cursor.executescript("""
            CREATE TABLE alert_rules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                rule_type TEXT,
                threshold INTEGER,
                window_minutes INTEGER,
                cooldown_minutes INTEGER,
                severity TEXT
            );
            CREATE TABLE log_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id INTEGER,
                source_ip TEXT,
                timestamp TEXT,
                level TEXT,
                method TEXT,
                path TEXT,
                status_code INTEGER,
                message TEXT,
                raw_log TEXT,
                format_type TEXT
            );
            CREATE TABLE anomalies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                rule_id INTEGER,
                run_id INTEGER,
                severity TEXT,
                description TEXT,
                detected_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
        """)
        self.conn.commit()

    def _insert_rule(self, name: str, r_type: str, threshold: int, window: int, cooldown: int, sev: str) -> int:
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT INTO alert_rules (name, rule_type, threshold, window_minutes, cooldown_minutes, severity)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (name, r_type, threshold, window, cooldown, sev))
        self.conn.commit()
        return cursor.lastrowid

    def test_evaluate_error_spike_triggers_correctly(self) -> None:
        rule_id = self._insert_rule("High Errors", "error_spike", 5, 5, 10, "HIGH")
        
        cursor = self.conn.cursor()
        for _ in range(6):
            cursor.execute("INSERT INTO log_entries (timestamp, level) VALUES (?, ?)", 
                           (self.ref_time_str, "ERROR"))
        self.conn.commit()

        self.engine.evaluate_rules(self.ref_time_str)
        anomalies = get_anomalies(self.conn)

        self.assertEqual(len(anomalies), 1)
        self.assertEqual(anomalies[0]["rule_id"], rule_id)
        self.assertEqual(anomalies[0]["severity"], "HIGH")
        self.assertTrue("Error Spike" in anomalies[0]["description"])

    def test_cooldown_prevents_duplicate_firing(self) -> None:
        rule_id = self._insert_rule("IP Flood", "ip_flood", 10, 1, 15, "CRITICAL")
        
        # Simulate a previous anomaly 5 minutes ago (within the 15 min cooldown)
        past_time_str = (self.ref_time - timedelta(minutes=5)).strftime('%Y-%m-%d %H:%M:%S')
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT INTO anomalies (rule_id, severity, description, detected_at) 
            VALUES (?, ?, ?, ?)
        """, (rule_id, "CRITICAL", "Old anomaly", past_time_str))

        # Insert 15 logs from the same IP, which normally triggers the rule
        for _ in range(15):
            cursor.execute("INSERT INTO log_entries (timestamp, source_ip) VALUES (?, ?)", 
                           (self.ref_time_str, "10.0.0.1"))
        self.conn.commit()

        self.engine.evaluate_rules(self.ref_time_str)
        
        # Count anomalies. It should still only be 1 (the old one)
        anomalies = get_anomalies(self.conn)
        self.assertEqual(len(anomalies), 1)
        self.assertEqual(anomalies[0]["description"], "Old anomaly")

if __name__ == '__main__':
    unittest.main()