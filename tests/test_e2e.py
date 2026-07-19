import os
import sqlite3
import unittest
from pathlib import Path

# Override DB_PATH for tests before importing components
os.environ["DB_PATH"] = "e2e_test.db"

from db.init import init_db, DB_PATH
from parser.orchestrator import process_file
from db.repository import get_total_logs_count


class TestE2EPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Setup clean test database
        if Path(DB_PATH).exists():
            Path(DB_PATH).unlink()
        init_db(DB_PATH)
        
        cls.sample_dir = Path("sample_logs")
        cls.sample_dir.mkdir(exist_ok=True)
        
        cls.valid_log = cls.sample_dir / "e2e_valid.log"
        cls.empty_log = cls.sample_dir / "e2e_empty.log"
        cls.corrupt_log = cls.sample_dir / "e2e_corrupt.log"
        cls.tz_log = cls.sample_dir / "e2e_timezone.log"
        
        # Valid Apache log
        cls.valid_log.write_text('127.0.0.1 - - [10/Oct/2026:13:55:36 -0700] "GET /api HTTP/1.1" 200 2326\n')
        
        # Empty log
        cls.empty_log.write_text('')
        
        # Corrupt log containing binary data
        cls.corrupt_log.write_bytes(b'\x80\x81\x82 invalid binary chunk\n127.0.0.1 - - [10/Oct/2026:13:55:37 -0700] "GET / HTTP/1.1" 500 123\n')
        
        # ISO8601 App log with explicitly different timezone (Z suffix which validator fixes)
        cls.tz_log.write_text('2026-10-10T14:00:00Z [ERROR] App crashed on startup\n')
        cls.tz_log.write_text(
            "2026-10-10 14:00:00 [ERROR] [startup] App crashed on startup\n"
        )


    

    @classmethod
    def tearDownClass(cls):
        # Cleanup files
        for f in [cls.valid_log, cls.empty_log, cls.corrupt_log, cls.tz_log]:
            if f.exists():
                f.unlink()
        
        
            
    def test_01_valid_ingestion(self):
        process_file(self.valid_log)
        with sqlite3.connect(DB_PATH) as conn:
            count = get_total_logs_count(conn)
            self.assertGreaterEqual(count, 1, "Should successfully parse valid logs")
            
    def test_02_duplicate_ingestion(self):
        with sqlite3.connect(DB_PATH) as conn:
            initial_count = get_total_logs_count(conn)
            
        process_file(self.valid_log)  # Attempt duplicate ingest
        
        with sqlite3.connect(DB_PATH) as conn:
            new_count = get_total_logs_count(conn)
            self.assertEqual(initial_count, new_count, "Duplicate file ingestion should be skipped entirely")

    def test_03_empty_file_handling(self):
        process_file(self.empty_log)
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM ingestion_runs WHERE file_name = ?", (self.empty_log.name,))
            run_count = cursor.fetchone()[0]
            self.assertEqual(run_count, 0, "Empty files should abort before creating a run record")

    def test_04_corrupt_file_handling(self):
        # The pipeline shouldn't crash on decoding binary data, errors="replace" should bypass
        process_file(self.corrupt_log)
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT errors FROM ingestion_runs WHERE file_name = ?", (self.corrupt_log.name,))
            result = cursor.fetchone()
            self.assertIsNotNone(result, "Run should be created even for files with corrupt lines")
            self.assertGreater(result[0], 0, "Corrupt lines should be tallied as errors")
            
    def test_05_timezone_normalization(self):
        process_file(self.tz_log)
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT timestamp FROM log_entries WHERE message LIKE '%App crashed%'")
            ts = cursor.fetchone()[0]
            self.assertTrue(ts.startswith("2026-10-10T14:00:00"), "Z timezone specifier should be properly handled/normalized")

if __name__ == "__main__":
    unittest.main()