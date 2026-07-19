from abc import ABC, abstractmethod
from typing import Any


class BaseParser(ABC):
    """Abstract base class for all log extractors."""

    @abstractmethod
    def parse_line(self, line: str) -> dict[str, Any] | None:
        """
        Parse a single log line.

        Args:
            line: A raw log string.

        Returns:
            A dictionary containing extracted fields if parsed successfully,
            or None if the line is a continuation or malformed.
        """
        pass
    @abstractmethod
    def can_parse(self, line: str) -> bool:
        """
        Returns True if this parser recognizes the log format.
        """
        pass

    def flush(self) -> dict[str, Any] | None:
        """
        Flush any buffered log entries.
        Useful for stateful parsers that buffer multiline logs (e.g., stack traces).

        Returns:
            A dictionary of the buffered log entry, or None if empty.
        """
        return None
    