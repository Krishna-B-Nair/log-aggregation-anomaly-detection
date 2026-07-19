import re
from datetime import datetime
from typing import Any
from parser.base_parser import BaseParser


class NginxParser(BaseParser):
    """Parser for Nginx logs including upstream and request time."""

    def __init__(self) -> None:
        self.pattern = re.compile(
            r'^(?P<ip>\S+) \S+ \S+ \[(?P<timestamp>[^\]]+)\] '
            r'"(?P<method>[A-Z]+) (?P<path>\S+) HTTP/\d\.\d" '
            r'(?P<status>\d{3}) (?P<bytes>\d+|-) "[^"]*" "[^"]*" '
            r'(?P<request_time>\S+) (?P<upstream_time>\S+)'
        )
        
    def can_parse(self, line: str) -> bool:
        return bool(self.pattern.search(line))
    
    def parse_line(self, line: str) -> dict[str, Any] | None:
        """Extract fields from an Nginx log line and normalize timestamp."""
        match = self.pattern.search(line)
        if not match:
            return None

        data = match.groupdict()

        # Normalize timestamp
        raw_ts = data["timestamp"]
        try:
            dt_obj = datetime.strptime(raw_ts, "%d/%b/%Y:%H:%M:%S %z")
            data["timestamp"] = dt_obj.isoformat()
        except ValueError:
            pass

        if data["bytes"] == "-":
            data["bytes"] = "0"
        data["bytes"] = int(data["bytes"])
        data["status"] = int(data["status"])

        # Float conversion for timing metrics
        for field in ["request_time", "upstream_time"]:
            try:
                data[field] = float(data[field]) if data[field] != "-" else 0.0
            except ValueError:
                data[field] = 0.0

        return data