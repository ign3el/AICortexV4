"""Helper Utilities

Common utility functions.
"""

from datetime import datetime
from typing import Any, Dict


def format_timestamp(ts: datetime = None, format: str = "%Y-%m-%d %H:%M:%S") -> str:
    """Format a timestamp."""
    if ts is None:
        ts = datetime.now()
    return ts.strftime(format)


def truncate_string(s: str, max_length: int = 1000, suffix: str = "...") -> str:
    """Truncate string with ellipsis."""
    if len(s) <= max_length:
        return s
    return s[:max_length - len(suffix)] + suffix


def deep_sanitize(obj: Any) -> Any:
    """Deep sanitize an object for JSON serialization."""
    if isinstance(obj, dict):
        return {k: deep_sanitize(v) for k, v in obj.items() if not k.startswith("_")}
    elif isinstance(obj, list):
        return [deep_sanitize(i) for i in obj]
    elif isinstance(obj, (int, float, str, bool, type(None))):
        return obj
    else:
        return str(obj)
