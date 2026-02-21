"""Input Validation Utilities

Validates inputs and sanitizes data.
"""

from typing import Dict, Any
import re


class InputValidator:
    """Validates and sanitizes inputs."""
    
    @staticmethod
    def sanitize_path(path: str) -> str:
        """Sanitize a file path to prevent traversal attacks."""
        # Remove dangerous patterns
        path = path.replace("..", "")
        path = path.replace("//", "/")
        return path.strip("/\\")
    
    @staticmethod
    def validate_agent_name(name: str) -> bool:
        """Validate agent name format."""
        return bool(re.match(r'^[a-zA-Z0-9_-]+$', name))
    
    @staticmethod
    def truncate_string(s: str, max_length: int = 1000) -> str:
        """Truncate string to max length."""
        if len(s) > max_length:
            return s[:max_length] + "..."
        return s
