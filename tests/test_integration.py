import unittest
import sqlite3
import tempfile
from pathlib import Path
from unittest.mock import patch

from parser.orchestrator import process_file
from db.repository import get_entries

# Basic schema mapping to ensure our DB layers process queries natively
TEST_SCHEMA = """
CREATE TABLE IF NOT EXISTS ingestion_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_name TEXT,
    entries_parsed INTEGER DEFAULT 0,
    errors INTEGER DEFAULT 0,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS log_entries (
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
"""

class TestIntegrationRoundTrip(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.test_dir.name) / "test_integration.db"
        
        # Init DB schema
        with sqlite3.connect(self.db_path) as conn:
            conn.executescript(TEST_SCHEMA)
            
        # Mock DB_PATH so orchestrator uses this test DB
        self.patcher = patch("parser.orchestrator.DB_PATH", str(self.db_path))
        self.patcher.start()

    def tearDown(self):
        self.patcher.stop()

        import gc
        gc.collect()

        self.test_dir.cleanup()
    def test_full_pipeline_apache(self):
        """Test file drop -> detect -> parse -> validate -> insert for Apache logs."""
        log_file = Path(self.test_dir.name) / "apache.log"
        # 1 valid, 1 invalid status code to trigger validation failure
        log_file.write_text(
            '192.168.1.1 - - [10/Oct/2000:13:55:36 -0700] "GET /index.html HTTP/1.1" 200 1234\n'
            '999.999.999.999 - - [10/Oct/2000:13:55:37 -0700] "GET /badip HTTP/1.1" 200 1234\n', 
            encoding="utf-8"
        )
        
        process_file(log_file)
        
        with sqlite3.connect(self.db_path) as conn:
            entries = get_entries(conn)
            # Second line fails IP validation, so only 1 should be stored
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0]["source_ip"], "192.168.1.1")
            self.assertEqual(entries[0]["status_code"], 200)
            self.assertEqual(entries[0]["format_type"], "APACHE")
            self.assertEqual(entries[0]["timestamp"], "2000-10-10T13:55:36-07:00")

    def test_full_pipeline_invalid_status(self):
        """Test status code validator catching bad HTTP statuses."""
        log_file = Path(self.test_dir.name) / "apache_bad_status.log"
        log_file.write_text(
            '10.0.0.1 - - [10/Oct/2000:13:55:36 -0700] "GET / HTTP/1.1" 999 1234\n', 
            encoding="utf-8"
        )
        
        process_file(log_file)
        
        with sqlite3.connect(self.db_path) as conn:
            entries = get_entries(conn)
            # The 999 status code will trigger validation failure and drop the line
            self.assertEqual(len(entries), 0)
            