import ipaddress
import logging
from datetime import datetime
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

class LogValidator:
    """Validates and normalizes log entries to ensure database integrity."""

    @staticmethod
    def normalize_ip(ip_str: Optional[str]) -> Optional[str]:
        """Validates IPv4/IPv6 addresses."""
        if not ip_str or ip_str == "-":
            return None
        try:
            return str(ipaddress.ip_address(ip_str))
        except ValueError:
            logger.warning(f"Validation failed: Invalid IP address '{ip_str}'")
            return None

    @staticmethod
    def normalize_timestamp(ts_str: Optional[str]) -> Optional[str]:
        """Ensures the timestamp is a valid ISO 8601 string."""
        if not ts_str:
            return None
        try:
            # fromisoformat handles standard ISO 8601. Replace Z to support UTC parsing in 3.10-
            datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
            return ts_str
        except ValueError:
            logger.warning(f"Validation failed: Invalid ISO 8601 timestamp '{ts_str}'")
            return None

    @staticmethod
    def validate_status(status: Any) -> Optional[int]:
        """Ensures HTTP status codes are within valid 100-599 ranges."""
        if status is None:
            return None
        try:
            code = int(status)
            if 100 <= code <= 599:
                return code
        except (ValueError, TypeError):
            pass
            
        logger.warning(f"Validation failed: Invalid HTTP status code '{status}'")
        return None

    @classmethod
    def validate_and_normalize(cls, entry: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Runs all validation rules against an entry. 
        Returns the normalized entry or None if critical fields are invalid.
        """
        if not entry:
            return None

        # IPs aren't always present (e.g., in App logs), but if they are, they must be valid
        if "source_ip" in entry and entry["source_ip"]:
            valid_ip = cls.normalize_ip(entry["source_ip"])
            if not valid_ip and entry["source_ip"] != "-":
                return None
            entry["source_ip"] = valid_ip

        # Timestamps are critical. If present and invalid, discard entry.
        if "timestamp" in entry and entry["timestamp"]:
            valid_ts = cls.normalize_timestamp(entry["timestamp"])
            if not valid_ts:
                return None
            entry["timestamp"] = valid_ts

        # Status code check
        if entry.get("status_code") is not None:
            valid_status = cls.validate_status(entry["status_code"])
            if not valid_status:
                return None
            entry["status_code"] = valid_status

        # Standardize log levels to upper case
        if entry.get("level"):
            entry["level"] = str(entry["level"]).upper()

        return entry