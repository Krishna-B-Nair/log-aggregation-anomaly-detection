import unittest
from parser.apache_parser import ApacheParser
from parser.nginx_parser import NginxParser
from parser.app_parser import AppParser


class TestParsers(unittest.TestCase):

    def setUp(self) -> None:
        self.apache_parser = ApacheParser()
        self.nginx_parser = NginxParser()
        self.app_parser = AppParser()

    def test_apache_parser_valid(self):
        line = '127.0.0.1 - frank [10/Oct/2000:13:55:36 -0700] "GET /apache_pb.gif HTTP/1.0" 200 2326'
        result = self.apache_parser.parse_line(line)
        self.assertIsNotNone(result)
        self.assertEqual(result["ip"], "127.0.0.1")
        self.assertEqual(result["method"], "GET")
        self.assertEqual(result["status"], 200)
        self.assertEqual(result["bytes"], 2326)

    def test_nginx_parser_valid(self):
        line = '192.168.1.10 - - [19/Jun/2026:18:05:01 +0530] "POST /api/login HTTP/1.1" 500 128 "-" "-" 0.123 0.120'
        result = self.nginx_parser.parse_line(line)
        self.assertIsNotNone(result)
        self.assertEqual(result["ip"], "192.168.1.10")
        self.assertEqual(result["status"], 500)
        self.assertEqual(result["request_time"], 0.123)
        self.assertEqual(result["upstream_time"], 0.120)

    def test_app_parser_single_line(self):
        line1 = "2026-06-19 18:05:01,123 [INFO] [auth] User login successful"
        line2 = "2026-06-19 18:05:02,000 [ERROR] [db] Connection dropped"
        
        result1 = self.app_parser.parse_line(line1)
        self.assertIsNone(result1)  # Buffered
        
        result2 = self.app_parser.parse_line(line2)
        self.assertIsNotNone(result2)  # Flushes line1
        self.assertEqual(result2["level"], "INFO")
        self.assertEqual(result2["module"], "auth")
        
        result3 = self.app_parser.flush()
        self.assertIsNotNone(result3)
        self.assertEqual(result3["level"], "ERROR")

    def test_app_parser_multiline(self):
        line1 = "2026-06-19 18:05:01,123 [CRITICAL] [core] NullPointerException"
        line2 = "    at com.module.Core.run(Core.java:42)"
        line3 = "    at java.base/java.lang.Thread.run(Thread.java:833)"
        
        self.assertIsNone(self.app_parser.parse_line(line1))
        self.assertIsNone(self.app_parser.parse_line(line2))
        self.assertIsNone(self.app_parser.parse_line(line3))
        
        result = self.app_parser.flush()
        self.assertIsNotNone(result)
        self.assertIn("NullPointerException", result["message"])
        self.assertIn("Core.java:42", result["message"])
        self.assertIn("Thread.java:833", result["message"])

    def test_malformed_lines(self):
        self.assertIsNone(self.apache_parser.parse_line("invalid log string"))
        self.assertIsNone(self.nginx_parser.parse_line("invalid log string"))
        self.assertIsNone(self.app_parser.parse_line("invalid log string"))


if __name__ == "__main__":
    unittest.main()