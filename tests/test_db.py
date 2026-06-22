import sqlite3
import unittest
from datetime import datetime, timezone

from db.init import SCHEMA
from db.repository import insert_entry, get_entries, get_by_severity, get_by_timerange
from db.ingestion import start_run, update_run_stats


class TestDBLayer(unittest.TestCase):
    def setUp(self) -> None:
        """Initialize in-memory SQLite database and load schema."""
        self.conn = sqlite3.connect(":memory:")
        # Execute schema from Day 1 init.py
        self.conn.executescript(SCHEMA)
        
        # Start a dummy ingestion run
        self.run_id = start_run(self.conn, "test_apache.log")

    def tearDown(self) -> None:
        """Close connection to drop in-memory DB."""
        self.conn.close()

    def test_ingestion_tracking(self) -> None:
        """Ensure ingestion runs are tracked and updated accurately."""
        update_run_stats(self.conn, self.run_id, entries_parsed=500, errors=5)
        self.conn.row_factory = sqlite3.Row
        
        row = self.conn.execute(
            "SELECT * FROM ingestion_runs WHERE id = ?", (self.run_id,)
        ).fetchone()
        
        self.assertIsNotNone(row)
        self.assertEqual(row["file_name"], "test_apache.log")
        self.assertEqual(row["entries_parsed"], 500)
        self.assertEqual(row["errors"], 5)

    def test_crud_log_entries(self) -> None:
        """Ensure log entries can be inserted and queried cleanly."""
        entry = {
            "source_ip": "192.168.1.100",
            "timestamp": "2026-06-16T20:10:00Z",
            "level": "ERROR",
            "method": "POST",
            "path": "/api/v1/auth",
            "status_code": 500,
            "message": "Connection timed out",
            "raw_log": "192.168.1.100 - - [16/Jun/2026:20:10:00 +0000] Connection timed out",
            "format_type": "APP"
        }
        
        inserted_id = insert_entry(self.conn, self.run_id, entry)
        self.assertIsNotNone(inserted_id)

        # Test base retrieval
        entries = get_entries(self.conn)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["message"], "Connection timed out")

        # Test severity filtering
        errors = get_by_severity(self.conn, "ERROR")
        self.assertEqual(len(errors), 1)

        infos = get_by_severity(self.conn, "INFO")
        self.assertEqual(len(infos), 0)

        # Test timerange filtering
        in_range = get_by_timerange(
            self.conn, "2026-06-16T20:00:00Z", "2026-06-16T20:30:00Z"
        )
        self.assertEqual(len(in_range), 1)

        out_range = get_by_timerange(
            self.conn, "2026-06-17T20:00:00Z", "2026-06-17T20:30:00Z"
        )
        self.assertEqual(len(out_range), 0)


if __name__ == "__main__":
    unittest.main()