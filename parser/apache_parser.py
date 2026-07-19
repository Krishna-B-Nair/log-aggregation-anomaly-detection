import re
from datetime import datetime
from typing import Any
from parser.base_parser import BaseParser


class ApacheParser(BaseParser):
    """Parser for standard Apache Combined Log format."""

    def __init__(self) -> None:
        self.pattern = re.compile(
            r'^(?P<ip>\S+) \S+ \S+ \[(?P<timestamp>[^\]]+)\] '
            r'"(?P<method>[A-Z]+) (?P<path>\S+) HTTP/\d\.\d" '
            r'(?P<status>\d{3}) (?P<bytes>\d+|-)'
        )
    def can_parse(self, line: str) -> bool:
        return bool(self.pattern.search(line))
    def parse_line(self, line: str) -> dict[str, Any] | None:
        """Extract fields from an Apache log line and normalize timestamp."""
        match = self.pattern.search(line)
        if not match:
            return None

        data = match.groupdict()

        # Normalize timestamp: 10/Oct/2000:13:55:36 -0700 -> ISO 8601
        raw_ts = data["timestamp"]
        try:
            dt_obj = datetime.strptime(raw_ts, "%d/%b/%Y:%H:%M:%S %z")
            data["timestamp"] = dt_obj.isoformat()
        except ValueError:
            pass  # Leave as raw if parsing fails

        # Handle hyphen in bytes
        if data["bytes"] == "-":
            data["bytes"] = "0"
        data["bytes"] = int(data["bytes"])
        data["status"] = int(data["status"])

        return {
            "source_ip": data["ip"],
            "timestamp": data["timestamp"],
            "method": data["method"],
            "path": data["path"],
            "status_code": data["status"],
            "level": "INFO",
            "message": None,
            "raw_log": line.strip(),
            "format_type": "APACHE" 
        }