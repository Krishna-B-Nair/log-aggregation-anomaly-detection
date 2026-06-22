import unittest
import sqlite3
from db.init import SCHEMA
from db.repository import insert_entry, get_anomalies
from detector.sliding_window import SlidingWindowDetector

class TestSlidingWindowDetector(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(':memory:')
        self.conn.executescript(SCHEMA)
        
        # Create a dummy run ID
        cursor = self.conn.cursor()
        cursor.execute("INSERT INTO ingestion_runs (file_name) VALUES ('dummy.log')")
        self.run_id = cursor.lastrowid
        self.detector = SlidingWindowDetector(self.conn, self.run_id)

    def tearDown(self):
        self.conn.close()

    def _inject_logs(self, count, ip, level, status, timestamp):
        for _ in range(count):
            insert_entry(self.conn, self.run_id, {
                'source_ip': ip,
                'timestamp': timestamp,
                'level': level,
                'method': 'GET',
                'path': '/api/data',
                'status_code': status,
                'message': 'test log',
                'raw_log': 'raw data',
                'format_type': 'APP'
            })

    def test_error_spike_detection(self):
        # Insert 15 errors at the same minute (Threshold is 10)
        self._inject_logs(15, '10.0.0.1', 'ERROR', 500, '2026-06-22 19:30:00')
        
        self.detector.run_all_checks(reference_time='2026-06-22 19:30:00')
        anomalies = get_anomalies(self.conn)
        
        self.assertTrue(any('ERROR_SPIKE' in a['description'] for a in anomalies))

    def test_ip_flood_detection(self):
        # Insert 55 requests from one IP (Threshold is 50)
        self._inject_logs(55, '192.168.1.100', 'INFO', 200, '2026-06-22 19:30:00')
        
        self.detector.run_all_checks(reference_time='2026-06-22 19:30:00')
        anomalies = get_anomalies(self.conn)
        
        self.assertTrue(any('IP_FLOOD' in a['description'] for a in anomalies))

    def test_5xx_spike_detection(self):
        # Insert 25 5xx errors (Threshold is 20)
        self._inject_logs(25, '10.0.0.2', 'WARN', 502, '2026-06-22 19:30:00')
        
        self.detector.run_all_checks(reference_time='2026-06-22 19:30:00')
        anomalies = get_anomalies(self.conn)
        
        self.assertTrue(any('ENDPOINT_5XX_SPIKE' in a['description'] for a in anomalies))

if __name__ == '__main__':
    unittest.main()