import re
from datetime import datetime
from typing import Any
from parser.base_parser import BaseParser


class AppParser(BaseParser):
    """
    Parser for custom multi-level application logs.
    Handles multiline logs (e.g., stack traces) using an internal buffer.
    """

    def __init__(self) -> None:
        # Example: 2026-06-19 18:05:01,123 [ERROR] [db_module] Connection timeout
        self.pattern = re.compile(
            r'^(?P<timestamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}(?:,\d+)?)\s+'
            r'\[(?P<level>[A-Z]+)\]\s+'
            r'\[(?P<module>[^\]]+)\]\s+'
            r'(?P<message>.*)$'
        )
        self._buffer: dict[str, Any] | None = None

    def parse_line(self, line: str) -> dict[str, Any] | None:
        """
        Extract fields from an app log. If the line is a continuation,
        it appends to the internal buffer and returns None.
        Returns the completed previous log entry when a new one starts.
        """
        if not line.strip():
            return None

        match = self.pattern.search(line)
        
        if match:
            completed_log = self._buffer
            data = match.groupdict()
            
            raw_ts = data["timestamp"].replace(",", ".")
            try:
                if "." in raw_ts:
                    dt_obj = datetime.strptime(raw_ts, "%Y-%m-%d %H:%M:%S.%f")
                else:
                    dt_obj = datetime.strptime(raw_ts, "%Y-%m-%d %H:%M:%S")
                data["timestamp"] = dt_obj.isoformat()
            except ValueError:
                pass

            data["message"] = data["message"].strip()
            
            self._buffer = data
            self._buffer = {
                "source_ip": None,
                "timestamp": data["timestamp"],
                "method": None,
                "path": None,
                "status_code": None,
                "level": data["level"],
                "message": data["message"],
                "raw_log": line.rstrip(),
                "format_type": "APP",
            }
            return completed_log
        else:
            if self._buffer is not None:
                self._buffer["message"] += f"\n{line.rstrip()}"
            return None
    def can_parse(self, line: str) -> bool:
        return bool(self.pattern.search(line))

    def flush(self) -> dict[str, Any] | None:
        """Return and clear the final buffered log entry."""
        completed_log = self._buffer
        self._buffer = None
        return completed_log